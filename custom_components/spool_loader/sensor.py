"""One sensor for every toolhead."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import SpoolData, SpoolLoaderConfigEntry
from .const import DOMAIN, TOOLHEADS


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SpoolLoaderConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the four toolheads."""
    async_add_entities(ToolheadSensor(entry, head) for head in TOOLHEADS)


class ToolheadSensor(SensorEntity):
    """The spool on one toolhead; unknown while nothing is assigned."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "toolhead"
    _attr_icon = "mdi:printer-3d-nozzle"

    def __init__(self, entry: SpoolLoaderConfigEntry, head: int) -> None:
        """Connect the sensor to its toolhead."""
        self._data: SpoolData = entry.runtime_data
        self._head = str(head)
        self._attr_unique_id = f"{entry.entry_id}_{head}"
        self._attr_translation_placeholders = {"number": str(head)}
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name=entry.title, model="Spool Loader"
        )

    async def async_added_to_hass(self) -> None:
        """Refresh when the phone sends something."""
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, self._data.signal, self.async_write_ha_state
            )
        )

    @property
    def native_value(self) -> str | None:
        """For example Polymaker PLA Matte."""
        spool = self._data.spools.get(self._head)
        if spool is None:
            return None
        parts = (spool["brand"], spool["material"], spool["variant"])
        return " ".join(part for part in parts if part)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """The separate values, for cards and automations."""
        return self._data.spools.get(self._head)
