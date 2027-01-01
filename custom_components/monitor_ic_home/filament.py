"""Writes a filament profile to the Snapmaker U1.

Only names from the printer's own table are sent. U1 keeps a spool that it recognized by its
own RFID reader, and nothing is changed while the printer is working.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any

from homeassistant.exceptions import HomeAssistantError

from .const import DOMAIN

SAFE = re.compile(r"[A-Za-z0-9][A-Za-z0-9 .+_-]{0,39}")
GENERIC = ("generic", "default")
COLORS = {
    "white": "#FFFFFF",
    "black": "#000000",
    "gray": "#808080",
    "silver": "#C0C0C0",
    "red": "#D6001C",
    "orange": "#FF6A13",
    "yellow": "#FFD100",
    "gold": "#D4AF37",
    "green": "#00AE42",
    "light_green": "#8EDB5B",
    "blue": "#0A4BC3",
    "light_blue": "#5BC2E7",
    "purple": "#7D3AC1",
    "pink": "#FF77B7",
    "brown": "#7A4A26",
    "beige": "#E8D5B5",
    "transparent": "#F0F0F0",
}


@dataclass(frozen=True)
class Profile:
    """One filament as U1 and Snapmaker Orca name it."""

    vendor: str
    material: str
    subtype: str

    @property
    def name(self) -> str:
        """For example Snapmaker PLA SnapSpeed."""
        return " ".join(part for part in (self.vendor, self.material, self.subtype) if part)


def refuse(key: str, **values: str) -> HomeAssistantError:
    """A translated message for the person in front of Home Assistant."""
    return HomeAssistantError(
        translation_domain=DOMAIN, translation_key=key, translation_placeholders=values or None
    )


def table_name(heater: dict[str, Any]) -> str | None:
    """The file with the filaments for this nozzle."""
    try:
        size = round(float(heater["nozzle_diameter"]) * 10)
    except (KeyError, TypeError, ValueError):
        return None
    kind = str(heater.get("nozzle_volume_type") or "").strip().lower().replace("-", "_").replace(" ", "_")
    if size == 4:
        if kind not in ("standard", "high_flow"):
            return None
        return f"filament_para_{kind}_04.json"
    return f"filament_para_standard_{size:02d}.json" if size in (2, 6, 8) else None


def read_table(table: Any) -> dict[str, Profile]:
    """All filaments of one table by their name."""
    found: dict[str, Profile] = {}
    for key in table if isinstance(table, dict) else ():
        parts = key.removesuffix("_vol_speed").split("_") if key.endswith("_vol_speed") else []
        if len(parts) < 3:
            continue
        vendor, material, subtype = parts[0], "_".join(parts[1:-1]), parts[-1]
        if vendor.lower() == "generic":
            # U1 shows the general profiles without a variant.
            vendor, subtype = "Generic", ""
        elif subtype.lower() in GENERIC:
            subtype = ""
        profile = Profile(vendor, material, subtype)
        if all(SAFE.fullmatch(part) for part in (vendor, material, subtype or "x")) and " " not in material:
            found[profile.name] = profile
    return dict(sorted(found.items()))


def command(head: int, profile: Profile, color: str) -> str:
    """The printer command. Without FORCE, so U1 protects its own RFID spools."""
    if head not in (1, 2, 3, 4) or not re.fullmatch(r"#[0-9A-F]{6}", color):
        raise ValueError("wrong toolhead or color")
    return (
        f'SET_PRINT_FILAMENT_CONFIG CONFIG_EXTRUDER={head - 1} VENDOR="{profile.vendor}" '
        f'FILAMENT_TYPE={profile.material} FILAMENT_SUBTYPE="{profile.subtype}" '
        f"FILAMENT_COLOR_RGBA={color[1:]}FF"
    )


def check(status: dict[str, Any], head: int) -> None:
    """Refuse when the printer works, its state is unknown, or the spool is an official one."""
    machine = str((status.get("machine_state_manager") or {}).get("main_state", "")).upper()
    printing = str((status.get("print_stats") or {}).get("state", "")).lower()
    if machine not in ("IDLE", "0") or printing not in ("standby", "complete", "cancelled", "idle"):
        raise refuse("printer_busy")
    official = (status.get("print_task_config") or {}).get("filament_official")
    if not isinstance(official, list) or len(official) < head:
        raise refuse("printer_busy")
    if official[head - 1]:
        raise refuse("official_spool", number=str(head))
