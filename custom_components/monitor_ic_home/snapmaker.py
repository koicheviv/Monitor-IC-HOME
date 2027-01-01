"""Snapmaker U1: status over Moonraker, camera pictures and the chamber light."""

from __future__ import annotations

import asyncio
from datetime import timedelta
import json
import logging
from typing import Any
from urllib.parse import quote

from aiohttp import ClientError, ClientSession, ClientTimeout

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN
from .filament import Profile, check, command, read_table, refuse, table_name
from .model import PrinterData, Spool, clean, color, number

_LOGGER = logging.getLogger(__name__)
TIMEOUT = ClientTimeout(total=8)
MAX_JSON = 1_000_000
MAX_PICTURE = 4_000_000
HEARTBEAT_SECONDS = 10
OBJECTS = (
    "print_stats&display_status&print_task_config&webhooks&heater_bed"
    "&extruder&extruder1&extruder2&extruder3&led%20cavity_led&machine_state_manager"
)
PRINT_STATES = {
    "printing": "printing",
    "paused": "paused",
    "complete": "finished",
    "cancelled": "cancelled",
    "error": "failed",
    "standby": "idle",
    "idle": "idle",
    "ready": "idle",
}


async def _get(session: ClientSession, url: str, limit: int) -> bytes:
    async with session.get(url, timeout=TIMEOUT, allow_redirects=False) as response:
        if response.status != 200:
            raise ClientError(f"HTTP {response.status}")
        body = bytearray()
        async for chunk in response.content.iter_chunked(65536):
            body += chunk
            if len(body) > limit:
                raise ClientError("answer too long")
        return bytes(body)


async def async_read_status(session: ClientSession, host: str) -> dict[str, Any]:
    """Read all values of the printer in one request."""
    body = await _get(session, f"http://{host}:7125/printer/objects/query?{OBJECTS}", MAX_JSON)
    status = json.loads(body)["result"]["status"]
    if not isinstance(status, dict) or "print_stats" not in status:
        raise ValueError("not a Klipper status")
    return status


def parse(status: dict[str, Any]) -> PrinterData:
    """Translate the Klipper status."""
    stats = status.get("print_stats") or {}
    webhooks = status.get("webhooks") or {}
    ready = str(webhooks.get("state", "ready")).lower()
    data = PrinterData(state=PRINT_STATES.get(str(stats.get("state", "")).lower(), "idle"))
    message = clean(stats.get("message"))
    if ready == "startup":
        data.state = "preparing"
    elif ready != "ready":
        data.state = "failed"
        message = clean(webhooks.get("state_message")) or message
    data.message = message or None
    data.job = clean(stats.get("filename")) or None

    progress = number((status.get("display_status") or {}).get("progress"))
    if data.job and progress is not None and progress >= 0:
        data.progress = round(min(progress * 100 if progress <= 1 else progress, 100), 1)
    elapsed = number(stats.get("print_duration"))
    if data.state in ("printing", "paused") and elapsed and data.progress and data.progress >= 1:
        data.remaining_minutes = round(elapsed * (100 - data.progress) / data.progress / 60)
    info = stats.get("info") or {}
    for key, name in (("layer", "current_layer"), ("total_layers", "total_layer")):
        value = number(info.get(name))
        setattr(data, key, int(value) if value else None)

    data.bed = number((status.get("heater_bed") or {}).get("temperature"))
    for index in range(4):
        heater = status.get("extruder" if index == 0 else f"extruder{index}") or {}
        if (value := number(heater.get("temperature"))) is not None:
            data.nozzles[index + 1] = value
    led = (status.get("led cavity_led") or {}).get("color_data")
    if isinstance(led, list) and led and isinstance(led[0], list):
        data.light = any(number(part) for part in led[0])

    config = status.get("print_task_config") or {}

    def at(name: str, index: int) -> Any:
        values = config.get(name)
        return values[index] if isinstance(values, list) and index < len(values) else None

    for index in range(4):
        material = clean(at("filament_type", index))
        data.spools[str(index + 1)] = Spool(
            brand=clean(at("filament_vendor", index)) if material else "",
            material=material,
            variant=clean(at("filament_sub_type", index)) if material else "",
            color=color(at("filament_color_rgba", index)) if material else "",
        )
    return data


class SnapmakerCoordinator(DataUpdateCoordinator[PrinterData]):
    """Asks the U1 every few seconds."""

    has_camera = True
    has_picture = True
    slot_key = "toolhead"

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Prepare the connection."""
        super().__init__(
            hass, _LOGGER, config_entry=entry, name=f"{DOMAIN} U1", update_interval=timedelta(seconds=5)
        )
        self._host: str = entry.data[CONF_HOST]
        self._session = async_get_clientsession(hass)
        self._heartbeat_at = 0.0
        self._heartbeat_lock = asyncio.Lock()
        self._picture: tuple[str, bytes | None] = ("", None)
        self._tables: dict[str, dict[str, Profile]] = {}
        self._nozzles: dict[int, str | None] = {}
        self._table_retry_at = 0.0
        self._spool_lock = asyncio.Lock()
        self.chosen: dict[str, str | None] = {"toolhead": "1", "filament": None, "color": None}

    async def _async_update_data(self) -> PrinterData:
        try:
            status = await async_read_status(self._session, self._host)
            self._nozzles = {
                head: table_name(status.get("extruder" if head == 1 else f"extruder{head - 1}") or {})
                for head in range(1, 5)
            }
            await self._async_load_tables()
            return parse(status)
        except (ClientError, TimeoutError, ValueError, KeyError, TypeError) as err:
            raise UpdateFailed("The Snapmaker U1 did not answer") from err

    async def async_start(self) -> None:
        """Get the first status."""
        await self.async_config_entry_first_refresh()

    async def async_stop(self) -> None:
        """Nothing stays open."""

    async def _async_load_tables(self) -> None:
        """Get the filament names for the installed nozzles, once after every start."""
        missing = {name for name in self._nozzles.values() if name} - self._tables.keys()
        if not missing or self.hass.loop.time() < self._table_retry_at:
            return
        self._table_retry_at = self.hass.loop.time() + 300
        for name in missing:
            try:
                body = await _get(
                    self._session, f"http://{self._host}:7125/server/files/config/snapmaker/{name}", MAX_JSON
                )
                if profiles := read_table(json.loads(body)):
                    self._tables[name] = profiles
            except (ClientError, TimeoutError, ValueError) as err:
                _LOGGER.debug("No filament table %s: %s", name, err)

    def filaments(self, head: int) -> dict[str, Profile]:
        """The filaments that U1 knows for the nozzle of this toolhead."""
        return self._tables.get(self._nozzles.get(head) or "", {})

    async def async_set_spool(self, head: int, filament: str, color: str) -> None:
        """Write a filament to one toolhead and wait until U1 confirms it."""
        profile = self.filaments(head).get(filament)
        if profile is None:
            raise refuse("unknown_filament", number=str(head))
        script = command(head, profile, color.upper())
        async with self._spool_lock:
            try:
                check(await async_read_status(self._session, self._host), head)
                await self._async_script(script)
                for _ in range(5):
                    await asyncio.sleep(1)
                    now = parse(await async_read_status(self._session, self._host)).spools[str(head)]
                    wanted = (profile.vendor.lower(), profile.material.lower(), profile.subtype.lower())
                    if (now.brand.lower(), now.material.lower(), now.variant.lower()) == wanted and (
                        now.color == color.upper()
                    ):
                        break
                else:
                    raise refuse("not_confirmed")
            except (ClientError, TimeoutError, ValueError, KeyError, TypeError) as err:
                raise refuse("no_answer") from err
        await self.async_request_refresh()

    async def async_set_light(self, on: bool) -> None:
        """Switch the chamber light."""
        try:
            await self._async_script(f"SET_LED LED=cavity_led WHITE={int(on)}")
        except (ClientError, TimeoutError, ValueError) as err:
            raise refuse("no_answer") from err
        await self.async_request_refresh()

    async def _async_script(self, script: str) -> None:
        async with self._session.post(
            f"http://{self._host}:7125/printer/gcode/script", json={"script": script}, timeout=TIMEOUT
        ) as response:
            if response.status != 200:
                raise refuse("refused")

    async def _async_heartbeat(self) -> bool:
        """The U1 only takes pictures while somebody asks for them."""
        now = self.hass.loop.time()
        async with self._heartbeat_lock:
            if self._heartbeat_at and now - self._heartbeat_at < HEARTBEAT_SECONDS:
                return False
            async with (
                asyncio.timeout(8),
                self._session.ws_connect(f"http://{self._host}/websocket") as socket,
            ):
                await socket.send_json(
                    {
                        "jsonrpc": "2.0",
                        "id": 101,
                        "method": "camera.start_monitor",
                        "params": {"domain": "lan", "interval": 0},
                    }
                )
                async for message in socket:
                    if message.type.name == "TEXT" and message.json().get("id") == 101:
                        break
            started = not self._heartbeat_at or now - self._heartbeat_at > 3 * HEARTBEAT_SECONDS
            self._heartbeat_at = now
            return started

    async def async_camera_image(self) -> bytes | None:
        """One picture of the camera."""
        try:
            if await self._async_heartbeat():
                await asyncio.sleep(1.5)
            picture = await _get(
                self._session,
                f"http://{self._host}/server/files/camera/monitor.jpg?t={int(self.hass.loop.time() * 1000)}",
                MAX_PICTURE,
            )
        except (ClientError, TimeoutError, ValueError, TypeError):
            self._heartbeat_at = 0.0
            return None
        return picture if picture[:2] == b"\xff\xd8" and picture[-2:] == b"\xff\xd9" else None

    async def async_job_picture(self) -> bytes | None:
        """The preview of the current G-code file."""
        job = self.data.job or ""
        if not job:
            return None
        if self._picture[0] == job and self._picture[1]:
            return self._picture[1]
        base = f"http://{self._host}:7125/server/files"
        try:
            meta = json.loads(await _get(self._session, f"{base}/metadata?filename={quote(job)}", MAX_JSON))
            found = [t for t in meta["result"].get("thumbnails") or [] if t.get("relative_path")]
            if not found:
                return None
            path = max(found, key=lambda t: t.get("width") or 0)["relative_path"]
            if ".." in path.split("/") or path.startswith("/"):
                return None
            folder = job.rpartition("/")[0]
            path = f"{folder}/{path}" if folder and not path.startswith(folder) else path
            picture = await _get(self._session, f"{base}/gcodes/{quote(path)}", MAX_PICTURE)
        except (ClientError, TimeoutError, ValueError, KeyError, TypeError, AttributeError):
            return None
        self._picture = (job, picture)
        return picture
