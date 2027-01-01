"""Common parts of the entities."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import PrinterConfigEntry
from .const import CONF_KIND, DOMAIN, KIND_U1
from .model import PrinterData


class PrinterEntity(CoordinatorEntity):
    """Belongs to one printer."""

    _attr_has_entity_name = True

    def __init__(self, entry: PrinterConfigEntry, key: str) -> None:
        """Connect the entity with its printer."""
        super().__init__(entry.runtime_data.coordinator)
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        is_u1 = entry.data[CONF_KIND] == KIND_U1
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Snapmaker" if is_u1 else "Bambu Lab",
            model="U1" if is_u1 else None,
        )

    @property
    def printer(self) -> PrinterData:
        """The last reading."""
        return self.coordinator.data
