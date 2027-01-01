"""Shows the spools assigned with the Spool Loader phone app.

The phone reads the spool. Home Assistant only receives the finished result.
"""

from __future__ import annotations

import json
from typing import Any

from aiohttp.web import Request, Response
import voluptuous as vol

from homeassistant.components import webhook
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_WEBHOOK_ID, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN, MAX_BODY, TOOLHEADS

PLATFORMS = [Platform.SENSOR]

TEXT = vol.All(str, vol.Strip, vol.Length(max=80))

# Anything that is not listed here is refused, so no tag number can end up in Home Assistant.
MESSAGE = vol.Any(
    vol.Schema({vol.Required("action"): "test"}),
    vol.Schema(
        {
            vol.Required("action"): "cleared",
            vol.Required("toolhead"): vol.In(TOOLHEADS),
        }
    ),
    vol.Schema(
        {
            vol.Required("action"): "assigned",
            vol.Required("toolhead"): vol.In(TOOLHEADS),
            vol.Required("material"): vol.All(TEXT, vol.Length(min=1)),
            vol.Optional("brand", default=""): TEXT,
            vol.Optional("variant", default=""): TEXT,
            vol.Optional("color", default=""): vol.Any(
                "", vol.All(str, vol.Match(r"^#[0-9A-Fa-f]{6}$"), vol.Upper)
            ),
        }
    ),
)


class SpoolData:
    """The last known spool of every toolhead, kept over a restart."""

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        """Prepare the storage."""
        self.signal = f"{DOMAIN}_{entry_id}"
        self.spools: dict[str, dict[str, Any]] = {}
        self._hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.{entry_id}")

    async def async_load(self) -> None:
        """Read the spools saved before the restart."""
        self.spools = await self._store.async_load() or {}

    async def async_remove(self) -> None:
        """Delete the saved spools."""
        await self._store.async_remove()

    async def async_apply(self, message: dict[str, Any]) -> None:
        """Save one message from the phone and refresh the sensors."""
        if message["action"] == "test":
            return
        head = str(message["toolhead"])
        if message["action"] == "cleared":
            self.spools.pop(head, None)
        else:
            self.spools[head] = {
                "brand": message["brand"],
                "material": message["material"],
                "variant": message["variant"],
                "color": message["color"],
                "assigned_at": dt_util.utcnow().isoformat(),
            }
        await self._store.async_save(self.spools)
        async_dispatcher_send(self._hass, self.signal)


type SpoolLoaderConfigEntry = ConfigEntry[SpoolData]


async def async_setup_entry(hass: HomeAssistant, entry: SpoolLoaderConfigEntry) -> bool:
    """Start listening for the phone."""
    data = SpoolData(hass, entry.entry_id)
    await data.async_load()
    entry.runtime_data = data

    async def handle(hass: HomeAssistant, webhook_id: str, request: Request) -> Response:
        if (request.content_length or 0) > MAX_BODY:
            return Response(status=413)
        body = await request.content.read(MAX_BODY + 1)
        if len(body) > MAX_BODY:
            return Response(status=413)
        try:
            message = MESSAGE(json.loads(body))
        except (ValueError, vol.Invalid):
            return Response(status=400)
        await data.async_apply(message)
        return Response(status=200)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    webhook.async_register(
        hass,
        DOMAIN,
        entry.title,
        entry.data[CONF_WEBHOOK_ID],
        handle,
        local_only=True,
        allowed_methods=["POST"],
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: SpoolLoaderConfigEntry) -> bool:
    """Stop listening for the phone."""
    webhook.async_unregister(hass, entry.data[CONF_WEBHOOK_ID])
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: SpoolLoaderConfigEntry) -> None:
    """Delete the saved spools together with the integration."""
    await SpoolData(hass, entry.entry_id).async_remove()
