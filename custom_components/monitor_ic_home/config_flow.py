"""Setup: one entry for every printer."""

from __future__ import annotations

from collections.abc import Mapping
import ipaddress
import re
from typing import Any
from urllib.parse import quote

from aiohttp import ClientError
import voluptuous as vol

from homeassistant.components import webhook
from homeassistant.config_entries import (
    SOURCE_REAUTH,
    SOURCE_USER,
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_HOST, CONF_NAME, CONF_WEBHOOK_ID
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.network import NoURLAvailableError, get_url
from homeassistant.helpers.selector import (
    QrCodeSelector,
    QrCodeSelectorConfig,
    QrErrorCorrectionLevel,
    SelectSelector,
    SelectSelectorConfig,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .bambu import WrongAccessCode, read_fingerprint, try_login
from .const import (
    CONF_ACCESS_CODE,
    CONF_FINGERPRINT,
    CONF_KIND,
    CONF_MODEL,
    CONF_SERIAL,
    DOMAIN,
    KIND_BAMBU,
    KIND_U1,
    MODELS,
)
from .snapmaker import async_read_status

PASSWORD = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))


def _host(value: str) -> str:
    """An IP address or a name, without http:// or a port."""
    host = re.sub(r"^https?://", "", value.strip()).strip("/")
    try:
        address = ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        if re.fullmatch(r"[A-Za-z0-9]([A-Za-z0-9.-]{0,250}[A-Za-z0-9])?", host):
            return host
        raise
    return str(address)


def phone_link(hass: HomeAssistant, webhook_id: str) -> str:
    """Address in the home network; the phone is on the same Wi-Fi."""
    base = get_url(hass, allow_external=False, allow_cloud=False, prefer_external=False)
    return base + webhook.async_generate_path(webhook_id)


def _phone_form(link: str) -> vol.Schema:
    return vol.Schema(
        {
            vol.Optional("qr"): QrCodeSelector(
                QrCodeSelectorConfig(
                    data=f"monitorichome://spools?url={quote(link, safe='')}",
                    scale=5,
                    error_correction_level=QrErrorCorrectionLevel.QUARTILE,
                )
            )
        }
    )


class MonitorFlow(ConfigFlow, domain=DOMAIN):
    """Adds one printer."""

    VERSION = 1

    def __init__(self) -> None:
        """Start empty."""
        self._title = ""
        self._data: dict[str, Any] = {}
        self._entered: dict[str, Any] = {}
        self._code_refused = False

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Choose the printer."""
        return self.async_show_menu(step_id="user", menu_options=[KIND_U1, KIND_BAMBU])

    async def async_step_snapmaker_u1(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Connect with the U1."""
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                host = _host(user_input[CONF_HOST])
                await async_read_status(async_get_clientsession(self.hass), host)
            except (ClientError, TimeoutError):
                errors["base"] = "cannot_connect"
            except (ValueError, KeyError, TypeError):
                errors["base"] = "not_this_printer"
            else:
                if self.source != SOURCE_USER:
                    entry = self._entry()
                    return self.async_update_reload_and_abort(entry, data_updates={CONF_HOST: host})
                await self.async_set_unique_id(f"u1_{host}", raise_on_progress=False)
                self._abort_if_unique_id_configured()
                self._title = user_input[CONF_NAME].strip() or "Snapmaker U1"
                self._data = {
                    CONF_KIND: KIND_U1,
                    CONF_HOST: host,
                    CONF_WEBHOOK_ID: webhook.async_generate_id(),
                }
                return await self.async_step_phone()
        fields: dict[Any, Any] = {}
        if self.source == SOURCE_USER:
            fields[vol.Required(CONF_NAME, default="Snapmaker U1")] = str
            fields[vol.Required(CONF_HOST)] = str
        else:
            fields[vol.Required(CONF_HOST, default=self._entry().data[CONF_HOST])] = str
        return self.async_show_form(
            step_id=KIND_U1,
            data_schema=self.add_suggested_values_to_schema(vol.Schema(fields), user_input),
            errors=errors,
        )

    async def async_step_phone(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Show the code for the phone; it may also be scanned later."""
        if user_input is None:
            try:
                link = phone_link(self.hass, self._data[CONF_WEBHOOK_ID])
            except NoURLAvailableError:
                link = ""
            if link:
                return self.async_show_form(
                    step_id="phone",
                    data_schema=_phone_form(link),
                    description_placeholders={"link": link},
                )
        return self.async_create_entry(title=self._title, data=self._data)

    async def async_step_bambu(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask for the values shown on the printer."""
        errors: dict[str, str] = {}
        if self._code_refused:
            self._code_refused = False
            errors["base"] = "wrong_access_code"
        if user_input is not None:
            self._entered = {key: value for key, value in user_input.items() if key != CONF_ACCESS_CODE}
            code = user_input[CONF_ACCESS_CODE].strip()
            serial = user_input.get(CONF_SERIAL, "").strip().upper()
            try:
                host = _host(user_input[CONF_HOST])
            except ValueError:
                errors[CONF_HOST] = "wrong_host"
            if not re.fullmatch(r"[A-Za-z0-9]{8}", code):
                errors[CONF_ACCESS_CODE] = "wrong_code_format"
            if self.source == SOURCE_USER and not re.fullmatch(r"[A-Z0-9._-]{6,64}", serial):
                errors[CONF_SERIAL] = "wrong_serial"
            if not errors:
                try:
                    found = await self.hass.async_add_executor_job(read_fingerprint, host)
                except OSError:
                    errors["base"] = "cannot_connect"
                else:
                    self._data = {CONF_HOST: host, CONF_ACCESS_CODE: code, CONF_FINGERPRINT: found}
                    if self.source == SOURCE_USER:
                        await self.async_set_unique_id(f"bambu_{serial}", raise_on_progress=False)
                        self._abort_if_unique_id_configured()
                        self._title = user_input[CONF_NAME].strip() or "Bambu P1S"
                        self._data |= {
                            CONF_KIND: KIND_BAMBU,
                            CONF_SERIAL: serial,
                            CONF_MODEL: user_input[CONF_MODEL],
                        }
                    elif found == self._entry().data[CONF_FINGERPRINT]:
                        return await self.async_step_certificate({})
                    return await self.async_step_certificate()
        fields: dict[Any, Any] = {}
        if self.source == SOURCE_USER:
            fields[vol.Required(CONF_NAME, default="Bambu P1S")] = str
            fields[vol.Required(CONF_MODEL, default="p1")] = SelectSelector(
                SelectSelectorConfig(options=list(MODELS), translation_key="model")
            )
            fields[vol.Required(CONF_HOST)] = str
            fields[vol.Required(CONF_SERIAL)] = str
        else:
            fields[vol.Required(CONF_HOST, default=self._entry().data[CONF_HOST])] = str
        fields[vol.Required(CONF_ACCESS_CODE)] = PASSWORD
        return self.async_show_form(
            step_id=KIND_BAMBU,
            data_schema=self.add_suggested_values_to_schema(vol.Schema(fields), self._entered),
            errors=errors,
        )

    async def async_step_certificate(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Confirm the certificate; only then the Access Code is sent."""
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                await self.hass.async_add_executor_job(
                    try_login,
                    self._data[CONF_HOST],
                    self._data[CONF_ACCESS_CODE],
                    self._data[CONF_FINGERPRINT],
                )
            except WrongAccessCode:
                self._code_refused = True
                return await self.async_step_bambu()
            except OSError:
                errors["base"] = "cannot_connect"
            else:
                if self.source != SOURCE_USER:
                    return self.async_update_reload_and_abort(self._entry(), data_updates=self._data)
                return self.async_create_entry(title=self._title, data=self._data)
        found = self._data[CONF_FINGERPRINT].upper()
        return self.async_show_form(
            step_id="certificate",
            data_schema=vol.Schema({}),
            errors=errors,
            description_placeholders={
                "host": self._data[CONF_HOST],
                "fingerprint": " ".join(found[i : i + 4] for i in range(0, len(found), 4)),
            },
        )

    def _entry(self) -> ConfigEntry:
        return self._get_reauth_entry() if self.source == SOURCE_REAUTH else self._get_reconfigure_entry()

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """A new address or Access Code."""
        if self._entry().data[CONF_KIND] == KIND_U1:
            return await self.async_step_snapmaker_u1()
        return await self.async_step_bambu()

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        """The printer refused the Access Code."""
        return await self.async_step_bambu()

    @classmethod
    @callback
    def async_supports_options_flow(cls, config_entry: ConfigEntry) -> bool:
        """Only the U1 is connected with the phone."""
        return config_entry.data[CONF_KIND] == KIND_U1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Show the code for the phone again."""
        return PhoneOptionsFlow()


class PhoneOptionsFlow(OptionsFlow):
    """Shows the code for the phone."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """There is nothing to change."""
        if user_input is not None:
            return self.async_create_entry(data={})
        try:
            link = phone_link(self.hass, self.config_entry.data[CONF_WEBHOOK_ID])
        except NoURLAvailableError:
            return self.async_abort(reason="no_local_address")
        return self.async_show_form(
            step_id="init", data_schema=_phone_form(link), description_placeholders={"link": link}
        )
