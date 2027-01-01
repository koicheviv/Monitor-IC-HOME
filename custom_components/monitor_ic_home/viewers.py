"""Knows whether somebody has the page open, and frees the Bambu printers afterwards."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_call_later

from .const import CONF_KIND, DOMAIN, KIND_BAMBU

LEAVE_SECONDS = 120
VIEWERS = f"{DOMAIN}_viewers"


class Viewers:
    """All open pages, on every computer and phone."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Start without pages."""
        self._hass = hass
        self._open = 0
        self._cancel: Callable[[], None] | None = None

    @callback
    def async_enter(self) -> Callable[[], None]:
        """A page was opened; the result is called when it is left or its connection is lost."""
        self._open += 1
        if self._cancel:
            self._cancel()
            self._cancel = None
        gone = False

        @callback
        def leave() -> None:
            nonlocal gone
            if gone:
                return
            gone = True
            self._open -= 1
            if not self._open:
                self._cancel = async_call_later(self._hass, LEAVE_SECONDS, self._async_free)

        return leave

    async def _async_free(self, _now: datetime) -> None:
        self._cancel = None
        for entry in self._hass.config_entries.async_entries(DOMAIN):
            if entry.state is not ConfigEntryState.LOADED or entry.data[CONF_KIND] != KIND_BAMBU:
                continue
            printer = entry.runtime_data.coordinator
            if printer.wanted and not printer.stay:
                await printer.async_set_wanted(False)


@callback
def async_setup_viewers(hass: HomeAssistant) -> None:
    """Listen for the pages."""
    hass.data[VIEWERS] = Viewers(hass)
    websocket_api.async_register_command(hass, _watch)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/watch"})
@callback
def _watch(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    connection.subscriptions[msg["id"]] = hass.data[VIEWERS].async_enter()
    connection.send_result(msg["id"])
