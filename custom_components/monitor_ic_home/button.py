"""Sends the chosen spool to the Snapmaker U1."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import PrinterConfigEntry
from .entity import PrinterEntity
from .filament import COLORS, refuse


async def async_setup_entry(
    hass: HomeAssistant, entry: PrinterConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add the button."""
    if entry.runtime_data.phone:
        async_add_entities([SendSpool(entry)])


class SendSpool(PrinterEntity, ButtonEntity):
    """Writes the choice to the printer."""

    _attr_icon = "mdi:send"

    def __init__(self, entry: PrinterConfigEntry) -> None:
        """Remember where the spools of the phone are."""
        super().__init__(entry, "send_spool")
        self._phone = entry.runtime_data.phone

    async def async_press(self) -> None:
        """Send and wait for the confirmation of U1."""
        chosen = self.coordinator.chosen
        head, filament, color = chosen["toolhead"], chosen["filament"], chosen["color"]
        if not filament or color not in COLORS:
            raise refuse("choose_first")
        await self.coordinator.async_set_spool(int(head), filament, COLORS[color])
        await self._phone.async_forget_spool(head)
