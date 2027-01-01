"""The chamber light."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import ColorMode, LightEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import PrinterConfigEntry
from .entity import PrinterEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: PrinterConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add the light."""
    async_add_entities([ChamberLight(entry, "chamber_light")])


class ChamberLight(PrinterEntity, LightEntity):
    """Switches the chamber light."""

    _attr_color_mode = ColorMode.ONOFF
    _attr_supported_color_modes = {ColorMode.ONOFF}

    @property
    def is_on(self) -> bool | None:
        """What the printer reports."""
        return self.printer.light

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Switch on."""
        await self.coordinator.async_set_light(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Switch off."""
        await self.coordinator.async_set_light(False)
