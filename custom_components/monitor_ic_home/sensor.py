"""Status, temperatures and spools."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import voluptuous as vol

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, UnitOfTemperature, UnitOfTime
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv, entity_platform
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import PrinterConfigEntry
from .const import CONF_KIND, KIND_U1, STATES
from .entity import PrinterEntity
from .filament import refuse
from .model import PrinterData, Spool


@dataclass(frozen=True, kw_only=True)
class PrinterSensorDescription(SensorEntityDescription):
    """A sensor and where its value is."""

    value: Callable[[PrinterData], Any]


TEMPERATURE = {
    "device_class": SensorDeviceClass.TEMPERATURE,
    "state_class": SensorStateClass.MEASUREMENT,
    "native_unit_of_measurement": UnitOfTemperature.CELSIUS,
    "suggested_display_precision": 0,
}

SENSORS = (
    PrinterSensorDescription(
        key="status",
        device_class=SensorDeviceClass.ENUM,
        options=[state for state in STATES if state != "offline"],
        icon="mdi:printer-3d",
        value=lambda data: None if data.state == "offline" else data.state,
    ),
    PrinterSensorDescription(
        key="progress",
        native_unit_of_measurement=PERCENTAGE,
        suggested_display_precision=0,
        icon="mdi:progress-clock",
        value=lambda data: data.progress,
    ),
    PrinterSensorDescription(
        key="remaining",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        value=lambda data: data.remaining_minutes,
    ),
    PrinterSensorDescription(key="job", icon="mdi:file-cad-box", value=lambda data: data.job),
    PrinterSensorDescription(key="layer", icon="mdi:layers", value=lambda data: data.layer),
    PrinterSensorDescription(key="total_layers", icon="mdi:layers-triple", value=lambda data: data.total_layers),
    PrinterSensorDescription(key="bed", value=lambda data: data.bed, **TEMPERATURE),
    PrinterSensorDescription(key="message", icon="mdi:message-alert", value=lambda data: data.message),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: PrinterConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add the sensors; a new AMS is added when the printer reports it."""
    coordinator = entry.runtime_data.coordinator
    is_u1 = entry.data[CONF_KIND] == KIND_U1
    if is_u1:
        entity_platform.async_get_current_platform().async_register_entity_service(
            "set_spool",
            {
                vol.Required("filament"): cv.string,
                vol.Required("color"): vol.All(vol.Coerce(tuple), vol.ExactSequence((cv.byte,) * 3)),
            },
            "async_set_spool",
        )
    async_add_entities(PrinterSensor(entry, description) for description in SENSORS)
    async_add_entities(
        NozzleSensor(entry, number, is_u1) for number in (range(1, 5) if is_u1 else range(1, 2))
    )
    known: set[str] = set()

    @callback
    def add_spools() -> None:
        new = [slot for slot in coordinator.data.spools if slot not in known]
        if new:
            known.update(new)
            async_add_entities(SpoolSensor(entry, slot) for slot in new)

    add_spools()
    entry.async_on_unload(coordinator.async_add_listener(add_spools))


class NoSpool:
    """Explains that the action needs a toolhead of the Snapmaker U1."""

    async def async_set_spool(self, filament: str, color: tuple[int, int, int]) -> None:
        """Refuse."""
        raise refuse("not_a_toolhead")


class PrinterSensor(NoSpool, PrinterEntity, SensorEntity):
    """One value of the printer."""

    entity_description: PrinterSensorDescription

    def __init__(self, entry: PrinterConfigEntry, description: PrinterSensorDescription) -> None:
        """Remember which value to show."""
        super().__init__(entry, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        """The value, shortened to what Home Assistant accepts."""
        value = self.entity_description.value(self.printer)
        return value[:255] if isinstance(value, str) else value


class NozzleSensor(NoSpool, PrinterEntity, SensorEntity):
    """The temperature of one nozzle."""

    def __init__(self, entry: PrinterConfigEntry, number: int, numbered: bool) -> None:
        """Remember the nozzle."""
        super().__init__(entry, "nozzle_number" if numbered else "nozzle")
        self.entity_description = SensorEntityDescription(key="nozzle", **TEMPERATURE)
        self._attr_translation_key = "nozzle_number" if numbered else "nozzle"
        self._attr_translation_placeholders = {"number": str(number)} if numbered else {}
        self._attr_unique_id = f"{entry.entry_id}_nozzle_{number}"
        self._number = number

    @property
    def native_value(self) -> float | None:
        """The temperature."""
        return self.printer.nozzles.get(self._number)


class SpoolSensor(PrinterEntity, SensorEntity):
    """The spool in one toolhead or AMS slot."""

    _attr_icon = "mdi:printer-3d-nozzle"

    def __init__(self, entry: PrinterConfigEntry, slot: str) -> None:
        """Remember the slot."""
        external = slot == "EXT"
        super().__init__(entry, "external_spool" if external else entry.runtime_data.coordinator.slot_key)
        self._attr_translation_placeholders = {} if external else {"number": slot}
        self._attr_unique_id = f"{entry.entry_id}_spool_{slot}"
        self._slot = slot
        self._phone = entry.runtime_data.phone

    async def async_set_spool(self, filament: str, color: tuple[int, int, int]) -> None:
        """Write a filament with any color to this toolhead."""
        if not self._phone:
            raise refuse("not_a_toolhead")
        await self.coordinator.async_set_spool(int(self._slot), filament.strip(), "#{:02X}{:02X}{:02X}".format(*color))
        await self._phone.async_forget_spool(self._slot)

    def _spool(self) -> tuple[Spool, str | None]:
        found = self._phone.get(self._slot) if self._phone else None
        return found or (self.printer.spools.get(self._slot, Spool()), None)

    @property
    def native_value(self) -> str | None:
        """For example Polymaker PLA Matte."""
        return self._spool()[0].name or None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """The separate values, for cards and automations."""
        spool, assigned_at = self._spool()
        values = {
            "slot": self._slot,
            "brand": spool.brand,
            "material": spool.material,
            "variant": spool.variant,
            "color": spool.color,
        }
        if self._phone:
            values["source"] = "phone" if assigned_at else "printer"
            values["assigned_at"] = assigned_at or ""
        return values
