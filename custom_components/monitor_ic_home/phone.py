"""Receives the spools read by the phone app (Snapmaker U1 only).

The phone reads the tags. Only the finished result arrives here, never tag numbers or keys.
"""

from __future__ import annotations

import json
from typing import Any

from aiohttp.web import Request, Response
import voluptuous as vol

from homeassistant.components import webhook
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_WEBHOOK_ID
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .model import Spool

MAX_BODY = 4096
TEXT = vol.All(str, vol.Strip, vol.Length(max=80))
TOOLHEAD = vol.In((1, 2, 3, 4))

# Anything that is not listed here is refused, so no tag number can end up in Home Assistant.
MESSAGE = vol.Any(
    vol.Schema({vol.Required("action"): "test"}),
    vol.Schema({vol.Required("action"): "cleared", vol.Required("toolhead"): TOOLHEAD}),
    vol.Schema(
        {
            vol.Required("action"): "assigned",
            vol.Required("toolhead"): TOOLHEAD,
            vol.Required("material"): vol.All(TEXT, vol.Length(min=1)),
            vol.Optional("brand", default=""): TEXT,
            vol.Optional("variant", default=""): TEXT,
            vol.Optional("color", default=""): vol.Any(
                "", vol.All(str, vol.Match(r"^#[0-9A-Fa-f]{6}$"), vol.Upper)
            ),
        }
    ),
)


class PhoneSpools:
    """Spools from the phone. U1 itself only knows a general name such as Generic PLA."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, coordinator: Any) -> None:
        """Prepare the storage."""
        self._hass = hass
        self._entry = entry
        self._coordinator = coordinator
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}")
        self._saved: dict[str, dict[str, Any]] = {}

    async def async_start(self) -> None:
        """Load the saved spools and listen for the phone."""
        self._saved = await self._store.async_load() or {}
        webhook.async_register(
            self._hass,
            DOMAIN,
            self._entry.title,
            self._entry.data[CONF_WEBHOOK_ID],
            self._async_handle,
            local_only=True,
            allowed_methods=["POST"],
        )

    def stop(self) -> None:
        """Stop listening."""
        webhook.async_unregister(self._hass, self._entry.data[CONF_WEBHOOK_ID])

    def _printer(self, head: str) -> list[str]:
        spool = (self._coordinator.data.spools if self._coordinator.data else {}).get(head, Spool())
        return [spool.brand, spool.material, spool.variant, spool.color]

    def get(self, head: str) -> tuple[Spool, str | None] | None:
        """The phone's spool while the printer does not report another one."""
        saved = self._saved.get(head)
        if saved is None:
            return None
        spool = Spool(saved["brand"], saved["material"], saved["variant"], saved["color"])
        now = self._printer(head)
        loaded = now[3] == spool.color and now[1] and spool.material.upper().startswith(now[1].upper()[:3])
        if now != saved["printer"] and not loaded:
            return None
        return spool, saved["assigned_at"]

    async def async_forget_spool(self, head: str) -> None:
        """Another spool was chosen in Home Assistant."""
        if self._saved.pop(head, None):
            await self._store.async_save(self._saved)
        self._coordinator.async_update_listeners()

    async def _async_handle(self, hass: HomeAssistant, webhook_id: str, request: Request) -> Response:
        if (request.content_length or 0) > MAX_BODY:
            return Response(status=413)
        body = await request.content.read(MAX_BODY + 1)
        if len(body) > MAX_BODY:
            return Response(status=413)
        try:
            message = MESSAGE(json.loads(body))
        except (ValueError, vol.Invalid):
            return Response(status=400)
        if message["action"] != "test":
            head = str(message["toolhead"])
            if message["action"] == "cleared":
                self._saved.pop(head, None)
            else:
                self._saved[head] = {
                    "brand": message["brand"],
                    "material": message["material"],
                    "variant": message["variant"],
                    "color": message["color"],
                    "assigned_at": dt_util.utcnow().isoformat(),
                    "printer": self._printer(head),
                }
            await self._store.async_save(self._saved)
            self._coordinator.async_update_listeners()
        # Home Assistant also answers 200 for unknown links; this text tells the phone that it is right.
        return Response(text=DOMAIN)


async def async_forget(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Delete the saved spools."""
    await Store(hass, 1, f"{DOMAIN}.{entry.entry_id}").async_remove()
