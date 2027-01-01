"""The Monitor-IC-HOME page in the sidebar and the card for dashboards."""

from __future__ import annotations

import hashlib
from pathlib import Path

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .viewers import async_setup_viewers

URL_PATH = "monitor-ic-home"
FILE = Path(__file__).parent / "frontend" / "monitor-ic-home.js"
LOADED = f"{DOMAIN}_page"


async def async_add_page(hass: HomeAssistant) -> None:
    """Show the page; the script is the same for all printers."""
    if LOADED not in hass.data:
        hass.data[LOADED] = ""
        async_setup_viewers(hass)
        address = f"/{DOMAIN}/monitor-ic-home.js"
        await hass.http.async_register_static_paths([StaticPathConfig(address, str(FILE), False)])
        content = await hass.async_add_executor_job(FILE.read_bytes)
        # A new version gets a new address, so that phones do not keep the old page.
        hass.data[LOADED] = f"{address}?v={hashlib.sha256(content).hexdigest()[:10]}"
        frontend.add_extra_js_url(hass, hass.data[LOADED])
    if hass.data[LOADED] and not frontend.async_panel_exists(hass, URL_PATH):
        await panel_custom.async_register_panel(
            hass,
            frontend_url_path=URL_PATH,
            webcomponent_name="monitor-ic-home-page",
            sidebar_title="Monitor-IC-HOME",
            sidebar_icon="mdi:printer-3d-nozzle",
            module_url=hass.data[LOADED],
            embed_iframe=False,
            require_admin=False,
        )


def remove_page(hass: HomeAssistant) -> None:
    """Hide the page together with the last printer."""
    frontend.async_remove_panel(hass, URL_PATH, warn_if_unknown=False)
