"""Chooses a spool for the Snapmaker U1; the button next to it sends the choice."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import PrinterConfigEntry
from .entity import PrinterEntity
from .filament import COLORS


async def async_setup_entry(
    hass: HomeAssistant, entry: PrinterConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add the three choices."""
    if entry.runtime_data.phone:
        async_add_entities(SpoolChoice(entry, key) for key in ("toolhead", "filament", "color"))


class SpoolChoice(PrinterEntity, SelectEntity):
    """One part of the choice. Nothing is sent from here."""

    def __init__(self, entry: PrinterConfigEntry, key: str) -> None:
        """Remember which part this is."""
        super().__init__(entry, f"set_{key}")
        self._key = key
        self._attr_icon = {
            "toolhead": "mdi:numeric",
            "filament": "mdi:printer-3d-nozzle",
            "color": "mdi:palette",
        }[key]

    @property
    def options(self) -> list[str]:
        """The filaments depend on the nozzle of the chosen toolhead."""
        if self._key == "toolhead":
            return ["1", "2", "3", "4"]
        if self._key == "color":
            return list(COLORS)
        return list(self.coordinator.filaments(int(self.coordinator.chosen["toolhead"])))

    @property
    def current_option(self) -> str | None:
        """The choice, if it is still possible."""
        chosen = self.coordinator.chosen[self._key]
        return chosen if chosen in self.options else None

    async def async_select_option(self, option: str) -> None:
        """Keep the choice until the button is pressed."""
        self.coordinator.chosen[self._key] = option
        self.coordinator.async_update_listeners()
