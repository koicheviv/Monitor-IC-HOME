"""The preview of the printed file (Snapmaker U1)."""

from __future__ import annotations

from homeassistant.components.image import ImageEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import PrinterConfigEntry
from .entity import PrinterEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: PrinterConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add the preview."""
    if entry.runtime_data.coordinator.has_picture:
        async_add_entities([JobPicture(hass, entry)])


class JobPicture(PrinterEntity, ImageEntity):
    """Changes together with the file."""

    _attr_content_type = "image/png"

    def __init__(self, hass: HomeAssistant, entry: PrinterConfigEntry) -> None:
        """Prepare the preview."""
        PrinterEntity.__init__(self, entry, "job_picture")
        ImageEntity.__init__(self, hass)
        self._job = self.printer.job
        self._attr_image_last_updated = dt_util.utcnow()

    @callback
    def _handle_coordinator_update(self) -> None:
        if self.printer.job != self._job:
            self._job = self.printer.job
            self._attr_image_last_updated = dt_util.utcnow()
        super()._handle_coordinator_update()

    async def async_image(self) -> bytes | None:
        """The preview of the current file."""
        picture = await self.coordinator.async_job_picture()
        if picture:
            self._attr_content_type = "image/jpeg" if picture[:2] == b"\xff\xd8" else "image/png"
        return picture
