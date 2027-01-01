"""Setup of Spool Loader: shows a QR code and a link for the phone."""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

import voluptuous as vol

from homeassistant.components import webhook
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_NAME, CONF_WEBHOOK_ID
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.network import NoURLAvailableError, get_url
from homeassistant.helpers.selector import (
    QrCodeSelector,
    QrCodeSelectorConfig,
    QrErrorCorrectionLevel,
)

from .const import DOMAIN


def phone_link(hass: HomeAssistant, webhook_id: str) -> str:
    """Address in the home network; the phone is on the same Wi-Fi."""
    base = get_url(hass, allow_external=False, allow_cloud=False, prefer_external=False)
    return base + webhook.async_generate_path(webhook_id)


def pairing_form(link: str) -> vol.Schema:
    """The QR code opens Spool Loader on the phone."""
    return vol.Schema(
        {
            vol.Optional("qr"): QrCodeSelector(
                QrCodeSelectorConfig(
                    data=f"spoolloader://homeassistant?url={quote(link, safe='')}",
                    scale=5,
                    error_correction_level=QrErrorCorrectionLevel.QUARTILE,
                )
            )
        }
    )


class SpoolLoaderConfigFlow(ConfigFlow, domain=DOMAIN):
    """Adds one printer."""

    VERSION = 1

    def __init__(self) -> None:
        """Create the private address once for the whole setup."""
        self._name = ""
        self._webhook_id = webhook.async_generate_id()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the printer name."""
        if user_input is not None:
            self._name = user_input[CONF_NAME].strip() or "Snapmaker U1"
            return await self.async_step_phone()
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_NAME, default="Snapmaker U1"): str}),
        )

    async def async_step_phone(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the QR code."""
        if user_input is not None:
            return self.async_create_entry(
                title=self._name, data={CONF_WEBHOOK_ID: self._webhook_id}
            )
        try:
            link = phone_link(self.hass, self._webhook_id)
        except NoURLAvailableError:
            return self.async_abort(reason="no_local_address")
        return self.async_show_form(
            step_id="phone",
            data_schema=pairing_form(link),
            description_placeholders={"link": link},
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Show the QR code again, for another phone."""
        return SpoolLoaderOptionsFlow()


class SpoolLoaderOptionsFlow(OptionsFlow):
    """Shows the QR code of an existing printer."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the QR code; there is nothing to change."""
        if user_input is not None:
            return self.async_create_entry(data={})
        try:
            link = phone_link(self.hass, self.config_entry.data[CONF_WEBHOOK_ID])
        except NoURLAvailableError:
            return self.async_abort(reason="no_local_address")
        return self.async_show_form(
            step_id="init",
            data_schema=pairing_form(link),
            description_placeholders={"link": link},
        )
