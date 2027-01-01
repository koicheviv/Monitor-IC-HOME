"""What the entities show, the same for every printer."""

from __future__ import annotations

from dataclasses import dataclass, field
import re


@dataclass(frozen=True)
class Spool:
    """The filament in one toolhead or slot."""

    brand: str = ""
    material: str = ""
    variant: str = ""
    color: str = ""

    @property
    def name(self) -> str:
        """For example Polymaker PLA Matte."""
        return " ".join(part for part in (self.brand, self.material, self.variant) if part)


@dataclass
class PrinterData:
    """One reading of a printer."""

    state: str = "offline"
    job: str | None = None
    progress: float | None = None
    remaining_minutes: int | None = None
    layer: int | None = None
    total_layers: int | None = None
    bed: float | None = None
    nozzles: dict[int, float] = field(default_factory=dict)
    light: bool | None = None
    message: str | None = None
    spools: dict[str, Spool] = field(default_factory=dict)


def clean(value: object) -> str:
    """Printers write NONE for a missing text."""
    text = "" if value is None else str(value).strip()
    return "" if text.upper() in ("NONE", "NULL") else text[:80]


def color(value: object) -> str:
    """#RRGGBB from RRGGBB or RRGGBBAA."""
    text = "" if value is None else str(value).strip().lstrip("#")
    return f"#{text[:6].upper()}" if re.fullmatch(r"[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?", text) else ""


def number(value: object) -> float | None:
    """A finite number or None."""
    try:
        result = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    return result if abs(result) < 1e9 else None
