"""Monitor-IC-HOME: 3D printers in the home network."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .bambu import BambuCoordinator
from .const import CONF_KIND, DOMAIN, KIND_U1
from .page import async_add_page, remove_page
from .phone import PhoneSpools, async_forget
from .snapmaker import SnapmakerCoordinator

PLATFORMS = [
    Platform.BUTTON,
    Platform.CAMERA,
    Platform.IMAGE,
    Platform.LIGHT,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
]


@dataclass
class Printer:
    """Everything that belongs to one printer."""

    coordinator: SnapmakerCoordinator | BambuCoordinator
    phone: PhoneSpools | None


type PrinterConfigEntry = ConfigEntry[Printer]


async def async_setup_entry(hass: HomeAssistant, entry: PrinterConfigEntry) -> bool:
    """Connect one printer."""
    await async_add_page(hass)
    is_u1 = entry.data[CONF_KIND] == KIND_U1
    coordinator = SnapmakerCoordinator(hass, entry) if is_u1 else BambuCoordinator(hass, entry)
    await coordinator.async_start()
    entry.runtime_data = Printer(coordinator, PhoneSpools(hass, entry, coordinator) if is_u1 else None)
    if entry.runtime_data.phone:
        await entry.runtime_data.phone.async_start()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: PrinterConfigEntry) -> bool:
    """Disconnect the printer."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    if entry.runtime_data.phone:
        entry.runtime_data.phone.stop()
    await entry.runtime_data.coordinator.async_stop()
    return True


async def async_remove_entry(hass: HomeAssistant, entry: PrinterConfigEntry) -> None:
    """Delete what was saved for the printer."""
    if not hass.config_entries.async_entries(DOMAIN):
        remove_page(hass)
    await async_forget(hass, entry)
