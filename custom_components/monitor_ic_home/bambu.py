"""Bambu Lab printers in the home network: status over MQTT and the P1/A1 camera.

The printer has its own certificate. Its fingerprint is confirmed once during the setup, and
the Access Code is only sent to a printer that shows exactly this certificate.
"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import json
import logging
import socket
import ssl
import struct
from typing import Any
import uuid

import paho.mqtt.client as mqtt

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CAMERA_MODELS,
    CONF_ACCESS_CODE,
    CONF_FINGERPRINT,
    CONF_MODEL,
    CONF_SERIAL,
    CONF_STAY,
    DOMAIN,
)
from .filament import refuse
from .model import PrinterData, Spool, clean, color, number

_LOGGER = logging.getLogger(__name__)
MQTT_PORT = 8883
CAMERA_PORT = 6000
USER = "bblp"
MAX_PICTURE = 8 * 1024 * 1024
# The P1 series accepts only a few connections at the same time, so the phone must get its turn.
CAMERA_IDLE_SECONDS = 12
RECONNECT_SECONDS = (60, 180)
# Sent for a few seconds after a print was cancelled; the state itself is FAILED, as for an error.
CANCELLED = (0x0300400C, 0x0500400E)
REFUSED = (4, 5, 134, 135)
PRINT_STATES = {
    "IDLE": "idle",
    "PREPARE": "preparing",
    "SLICING": "preparing",
    "INIT": "preparing",
    "RUNNING": "printing",
    "PAUSE": "paused",
    "FINISH": "finished",
    "FAILED": "failed",
}


class WrongCertificate(ssl.SSLError):
    """Another device, or the printer got a new certificate."""


class WrongAccessCode(Exception):
    """The printer refused the Access Code."""


def _check(certificate: bytes | None, fingerprint: str) -> None:
    if not certificate or hashlib.sha256(certificate).hexdigest() != fingerprint:
        raise WrongCertificate("The printer certificate is not the confirmed one")


class _PinnedSocket(ssl.SSLSocket):
    """Compares the certificate before anything, the Access Code included, is sent."""

    def do_handshake(self, block: bool = False) -> None:
        super().do_handshake(block)
        _check(self.getpeercert(binary_form=True), self.context.fingerprint)


class _PinnedContext(ssl.SSLContext):
    fingerprint = ""
    sslsocket_class = _PinnedSocket


def _context(fingerprint: str) -> _PinnedContext:
    context = _PinnedContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE  # replaced by the fingerprint check
    context.fingerprint = fingerprint
    return context


def read_fingerprint(host: str) -> str:
    """The certificate that the printer shows now. Nothing is sent. Blocking."""
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    with socket.create_connection((host, MQTT_PORT), 8) as raw, context.wrap_socket(raw) as secure:
        return hashlib.sha256(secure.getpeercert(binary_form=True) or b"").hexdigest()


def _client(access_code: str, fingerprint: str) -> mqtt.Client:
    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"MonitorICHome_{uuid.uuid4().hex[:12]}",
        reconnect_on_failure=True,
    )
    client.username_pw_set(USER, access_code)
    client.tls_set_context(_context(fingerprint))
    client.reconnect_delay_set(*RECONNECT_SECONDS)
    client.connect_timeout = 8
    return client


def try_login(host: str, access_code: str, fingerprint: str) -> None:
    """Sign in once to check the Access Code. Blocking."""
    client = _client(access_code, fingerprint)
    answer: list[int] = []

    def connected(client: mqtt.Client, _data: Any, _flags: Any, reason: Any, _props: Any) -> None:
        answer.append(reason.value)
        client.disconnect()

    client.on_connect = connected
    client.connect(host, MQTT_PORT, 20)
    try:
        for _ in range(40):
            if answer:
                break
            client.loop(0.25)
    finally:
        client.disconnect()
    if not answer:
        raise TimeoutError
    if answer[0]:
        raise WrongAccessCode


class Report:
    """The printer only sends what changed, so the last values are kept."""

    def __init__(self) -> None:
        """Start without values."""
        self.values: dict[str, Any] = {}
        self._units: list[dict[str, Any]] = []
        self._end: str | None = None

    def apply(self, payload: bytes) -> bool:
        """Add one report; False when it holds no printer status."""
        try:
            changed = json.loads(payload)["print"]
        except (ValueError, KeyError, TypeError):
            return False
        if not isinstance(changed, dict):
            return False
        before = str(self.values.get("gcode_state", "")).upper()
        ams = changed.get("ams")
        if isinstance(ams, dict) and isinstance(ams.get("ams"), list):
            self._units = [unit for unit in ams["ams"] if isinstance(unit, dict)]
        self.values.update({key: value for key, value in changed.items() if value is not None})
        state = str(self.values.get("gcode_state", "")).upper()
        error = number(self.values.get("print_error"))
        if error in CANCELLED:
            self._end = "cancelled"
        elif state == "FAILED":
            # Without a code nobody can tell any more whether it was cancelled.
            if self._end != "cancelled" and (error or self._end is None):
                self._end = "failed" if error else "stopped"
        elif state != before:
            self._end = None
        return "gcode_state" in self.values

    def data(self) -> PrinterData:
        """Translate the collected values."""
        values = self.values
        raw = str(values.get("gcode_state", "")).upper()
        data = PrinterData(state=PRINT_STATES.get(raw, "idle"))
        data.bed = number(values.get("bed_temper"))
        if (nozzle := number(values.get("nozzle_temper"))) is not None:
            data.nozzles[1] = nozzle
        if data.state != "idle":
            data.job = clean(values.get("subtask_name")) or clean(values.get("gcode_file")) or None
            data.progress = number(values.get("mc_percent"))
            for key, name in (("layer", "layer_num"), ("total_layers", "total_layer_num")):
                value = number(values.get(name))
                setattr(data, key, int(value) if value else None)
        if data.state in ("printing", "paused"):
            remaining = number(values.get("mc_remaining_time"))
            data.remaining_minutes = None if remaining is None else int(remaining)
        error = number(values.get("print_error"))
        if raw == "FAILED" and self._end:
            data.state = self._end
        if error and error not in CANCELLED:
            code = f"{int(error) & 0xFFFFFFFF:08X}"
            data.message = f"{code[:4]}-{code[4:]}"
        for light in values.get("lights_report") or []:
            if isinstance(light, dict) and light.get("node") == "chamber_light":
                data.light = light.get("mode") == "on"
        self._add_spools(data)
        return data

    def _add_spools(self, data: PrinterData) -> None:
        for position, unit in enumerate(self._units):
            unit_id = number(unit.get("id", position))
            trays = unit.get("tray")
            if unit_id is None or not isinstance(trays, list):
                continue
            unit_id = int(unit_id)
            # AMS HT units start at 128 and hold one spool each.
            name = f"HT{unit_id - 127}" if unit_id >= 128 else str(unit_id + 1)
            for index, tray in enumerate(trays):
                if isinstance(tray, dict):
                    slot = int(number(tray.get("id", index)) or 0) + 1
                    data.spools[name if unit_id >= 128 else f"{name}.{slot}"] = _spool(tray)
        external = self.values.get("vt_tray")
        if not isinstance(external, dict):
            slots = self.values.get("vir_slot")
            external = slots[0] if isinstance(slots, list) and slots else None
        if isinstance(external, dict):
            data.spools["EXT"] = _spool(external)


def _spool(tray: dict[str, Any]) -> Spool:
    material = clean(tray.get("tray_type"))
    if not material:
        return Spool()
    full = clean(tray.get("tray_sub_brands"))  # for example "PLA Matte", only with a Bambu tag
    variant = full[len(material) :].strip() if full.upper().startswith(material.upper()) else full
    return Spool(
        brand="Bambu Lab" if full else "",
        material=material,
        variant=variant,
        color=color(tray.get("tray_color")),
    )


class BambuCoordinator(DataUpdateCoordinator[PrinterData]):
    """Listens to the reports of one printer."""

    has_picture = False
    slot_key = "slot"

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Prepare the connection."""
        super().__init__(hass, _LOGGER, config_entry=entry, name=f"{DOMAIN} Bambu", update_interval=None)
        self._host: str = entry.data[CONF_HOST]
        self._serial: str = entry.data[CONF_SERIAL]
        self._code: str = entry.data[CONF_ACCESS_CODE]
        self._fingerprint: str = entry.data[CONF_FINGERPRINT]
        self.has_camera = entry.data[CONF_MODEL] in CAMERA_MODELS
        self.data = PrinterData()
        self._report = Report()
        self._client: mqtt.Client | None = None
        self.wanted = False
        self._camera: asyncio.Task[None] | None = None
        self._frame: bytes | None = None
        self._frame_ready = asyncio.Event()
        self._viewed_at = 0.0

    async def async_start(self) -> None:
        """Stay disconnected after every start, so that the printer is free for other apps."""
        self.last_update_success = False

    @property
    def stay(self) -> bool:
        """Whether the connection is kept when nobody has the page open."""
        return bool(self.config_entry and self.config_entry.options.get(CONF_STAY))

    def set_stay(self, on: bool) -> None:
        """Remember the choice, also over a restart."""
        if self.config_entry:
            self.hass.config_entries.async_update_entry(
                self.config_entry, options={**self.config_entry.options, CONF_STAY: on}
            )
        self.async_update_listeners()

    async def async_set_wanted(self, on: bool) -> None:
        """Take the connection, or free it for another app."""
        self.wanted = on
        if on and self._client is None:
            await self._async_connect()
        elif not on:
            await self.async_stop()
            self.last_update_success = False
        self.async_update_listeners()

    async def _async_connect(self) -> None:
        loop = self.hass.loop

        def connected(client: mqtt.Client, _data: Any, _flags: Any, reason: Any, _props: Any) -> None:
            if reason.value in REFUSED:
                client.disconnect()
                loop.call_soon_threadsafe(self._async_refused)
            elif not reason.value:
                client.subscribe(f"device/{self._serial}/report")
                self._publish({"pushing": {"sequence_id": "0", "command": "pushall"}})

        def disconnected(*_args: Any) -> None:
            loop.call_soon_threadsafe(self._async_lost)

        def message(_client: mqtt.Client, _data: Any, received: mqtt.MQTTMessage) -> None:
            loop.call_soon_threadsafe(self._async_report, bytes(received.payload))

        def connect() -> mqtt.Client:
            client = _client(self._code, self._fingerprint)
            client.on_connect = connected
            client.on_disconnect = disconnected
            client.on_message = message
            client.connect_async(self._host, MQTT_PORT, 20)
            return client

        self._client = await self.hass.async_add_executor_job(connect)
        self._client.loop_start()

    async def async_stop(self) -> None:
        """Close both connections."""
        if self._camera:
            self._camera.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._camera
        if client := self._client:
            self._client = None

            def stop() -> None:
                client.on_disconnect = None
                client.disconnect()
                client.loop_stop()

            await self.hass.async_add_executor_job(stop)

    @callback
    def _async_report(self, payload: bytes) -> None:
        if self._client is not None and self._report.apply(payload):
            self.async_set_updated_data(self._report.data())

    @callback
    def _async_lost(self) -> None:
        if self.last_update_success:
            self.async_set_update_error(UpdateFailed("The Bambu printer is not reachable"))

    @callback
    def _async_refused(self) -> None:
        self.async_set_update_error(UpdateFailed("The printer refused the Access Code"))
        if self.config_entry:
            self.config_entry.async_start_reauth(self.hass)

    def _publish(self, message: dict[str, Any]) -> bool:
        client = self._client
        if client is None or not client.is_connected():
            return False
        return client.publish(f"device/{self._serial}/request", json.dumps(message)).rc == 0

    async def async_set_light(self, on: bool) -> None:
        """Switch the chamber light."""
        sent = self._publish(
            {
                "system": {
                    "sequence_id": "0",
                    "command": "ledctrl",
                    "led_node": "chamber_light",
                    "led_mode": "on" if on else "off",
                    "led_on_time": 500,
                    "led_off_time": 500,
                    "loop_times": 0,
                    "interval_time": 0,
                }
            }
        )
        if not sent:
            raise refuse("no_answer")

    async def async_camera_image(self) -> bytes | None:
        """The newest picture. The camera is only connected while somebody is watching."""
        if not self.wanted:
            return None
        self._viewed_at = self.hass.loop.time()
        if self._camera is None or self._camera.done():
            self._frame = None
            self._frame_ready.clear()
            self._camera = self.hass.async_create_background_task(self._async_watch(), f"{DOMAIN} camera")
        if self._frame is None:
            with contextlib.suppress(TimeoutError):
                async with asyncio.timeout(10):
                    await self._frame_ready.wait()
        return self._frame

    async def async_job_picture(self) -> bytes | None:
        """Not available over the local network status."""
        return None

    async def _async_watch(self) -> None:
        writer: asyncio.StreamWriter | None = None
        try:
            async with asyncio.timeout(10):
                context = await self.hass.async_add_executor_job(_context, self._fingerprint)
                reader, writer = await asyncio.open_connection(
                    self._host, CAMERA_PORT, ssl=context, server_hostname=""
                )
                _check(
                    writer.get_extra_info("ssl_object").getpeercert(binary_form=True), self._fingerprint
                )
                writer.write(
                    struct.pack("<IIII32s32s", 0x40, 0x3000, 0, 0, USER.encode(), self._code.encode())
                )
                await writer.drain()
            while self.hass.loop.time() - self._viewed_at < CAMERA_IDLE_SECONDS:
                async with asyncio.timeout(12):
                    size = struct.unpack("<I", (await reader.readexactly(16))[:4])[0]
                    if not 4 <= size <= MAX_PICTURE:
                        raise ValueError("wrong picture size")
                    frame = await reader.readexactly(size)
                if frame[:2] == b"\xff\xd8" and frame[-2:] == b"\xff\xd9":
                    self._frame = frame
                    self._frame_ready.set()
        except (OSError, TimeoutError, ValueError, asyncio.IncompleteReadError) as err:
            _LOGGER.debug("Camera closed: %s", type(err).__name__)
            await asyncio.sleep(5)  # the printer needs a moment before the next try
        finally:
            if writer:
                writer.close()
