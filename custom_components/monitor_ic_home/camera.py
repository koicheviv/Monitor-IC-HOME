"""The printer camera."""

from __future__ import annotations

from homeassistant.components.camera import Camera
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import PrinterConfigEntry
from .entity import PrinterEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: PrinterConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add the camera."""
    if entry.runtime_data.coordinator.has_camera:
        async_add_entities([PrinterCamera(entry)])


class PrinterCamera(PrinterEntity, Camera):
    """Shows pictures while somebody is watching."""

    _attr_frame_interval = 1.5

    def __init__(self, entry: PrinterConfigEntry) -> None:
        """Prepare the camera."""
        PrinterEntity.__init__(self, entry, "camera")
        Camera.__init__(self)

    async def async_camera_image(self, width: int | None = None, height: int | None = None) -> bytes | None:
        """The newest picture."""
        return await self.coordinator.async_camera_image()
