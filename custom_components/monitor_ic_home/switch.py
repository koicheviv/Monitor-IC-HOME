"""Frees the connection of a Bambu printer for another app."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import PrinterConfigEntry
from .const import CONF_KIND, KIND_BAMBU
from .entity import PrinterEntity


NOTES = {
    "en": (
        "The P1S accepts only about 3 connections at the same time. Bambu Studio, Bambu Handy, "
        "Home Assistant and every phone with HOME count. If one cannot connect, close another."
    ),
    "bg": (
        "P1S приема само около 3 връзки едновременно. Броят се Bambu Studio, Bambu Handy, "
        "Home Assistant и всеки телефон с HOME. Ако някой не може да се свърже, затвори друг."
    ),
}


async def async_setup_entry(
    hass: HomeAssistant, entry: PrinterConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add the switch; the U1 has no such limit."""
    if entry.data[CONF_KIND] == KIND_BAMBU:
        async_add_entities([ConnectionSwitch(entry, "connection"), StaySwitch(entry, "stay_connected")])


class ConnectionSwitch(PrinterEntity, SwitchEntity):
    """On while Home Assistant uses the printer."""

    _attr_icon = "mdi:lan-connect"
    _attr_entity_category = EntityCategory.CONFIG

    @property
    def extra_state_attributes(self) -> dict[str, str]:
        """Explain why the switch exists, where it is used."""
        return {"note": NOTES.get(self.hass.config.language, NOTES["en"])}

    @property
    def available(self) -> bool:
        """Also usable while the printer is not connected."""
        return True

    @property
    def is_on(self) -> bool:
        """Whether Home Assistant wants the connection."""
        return self.coordinator.wanted

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Connect again."""
        await self.coordinator.async_set_wanted(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Free the printer, its camera included."""
        await self.coordinator.async_set_wanted(False)


class StaySwitch(PrinterEntity, SwitchEntity):
    """On to keep the connection when nobody has the page open, for example for automations."""

    _attr_icon = "mdi:pin"
    _attr_entity_category = EntityCategory.CONFIG

    @property
    def available(self) -> bool:
        """Also usable while the printer is not connected."""
        return True

    @property
    def is_on(self) -> bool:
        """The saved choice."""
        return self.coordinator.stay

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Keep the connection."""
        self.coordinator.set_stay(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Free the printer two minutes after the page is left."""
        self.coordinator.set_stay(False)
