"""Values of the printers and messages of the phone."""

import json
from unittest.mock import patch

import pytest
from homeassistant.exceptions import HomeAssistantError
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.monitor_ic_home.bambu import Report
from custom_components.monitor_ic_home.filament import check, command, read_table, table_name
from custom_components.monitor_ic_home.snapmaker import parse

DOMAIN = "monitor_ic_home"
TABLE = {"process_print_accel": 1, "generic_PLA_generic_vol_speed": 1, "generic_PLA_silk_vol_speed": 1,
         "generic_PLA-CF_generic_vol_speed": 1, "Snapmaker_PLA_SnapSpeed_vol_speed": 1,
         "Polymaker_PLA_generic_vol_speed": 1, 'x"_PLA_a_vol_speed': 1, "generic_A B_generic_vol_speed": 1}


def test_filament_names():
    profiles = read_table(TABLE)
    assert list(profiles) == ["Generic PLA", "Generic PLA-CF", "Polymaker PLA", "Snapmaker PLA SnapSpeed"]
    assert command(2, profiles["Snapmaker PLA SnapSpeed"], "#D6001C") == (
        'SET_PRINT_FILAMENT_CONFIG CONFIG_EXTRUDER=1 VENDOR="Snapmaker" FILAMENT_TYPE=PLA '
        'FILAMENT_SUBTYPE="SnapSpeed" FILAMENT_COLOR_RGBA=D6001CFF')
    assert 'VENDOR="Generic" FILAMENT_TYPE=PLA FILAMENT_SUBTYPE=""' in command(1, profiles["Generic PLA"], "#000000")
    for head, color in ((0, "#000000"), (5, "#000000"), (1, "red"), (1, "#00000G")):
        with pytest.raises(ValueError):
            command(head, profiles["Generic PLA"], color)
    assert table_name({"nozzle_diameter": 0.4, "nozzle_volume_type": "High Flow"}) == "filament_para_high_flow_04.json"
    assert table_name({"nozzle_diameter": 0.6}) == "filament_para_standard_06.json"
    assert table_name({"nozzle_diameter": 0.4}) is None and table_name({}) is None


@pytest.mark.parametrize(("machine", "printing", "official", "key"), [
    ("PRINTING", "standby", False, "printer_busy"), ("IDLE", "printing", False, "printer_busy"),
    ("IDLE", "paused", False, "printer_busy"), ("", "standby", False, "printer_busy"),
    ("IDLE", "standby", True, "official_spool"), ("IDLE", "standby", False, None)])
def test_when_a_spool_may_be_set(machine, printing, official, key):
    status = {"machine_state_manager": {"main_state": machine}, "print_stats": {"state": printing},
              "print_task_config": {"filament_official": [official] * 4}}
    if key is None:
        return check(status, 1)
    with pytest.raises(HomeAssistantError) as error:
        check(status, 1)
    assert error.value.translation_key == key


def u1(**changes):
    status = {
        "print_stats": {"state": "printing", "filename": "a/benchy.gcode", "print_duration": 600,
                        "message": "", "info": {"current_layer": 5, "total_layer": 50}},
        "display_status": {"progress": 0.25},
        "webhooks": {"state": "ready", "state_message": "Printer is ready"},
        "heater_bed": {"temperature": 60.1},
        "extruder": {"temperature": 220.0}, "extruder1": {"temperature": 30.0},
        "extruder2": {"temperature": 31.0}, "extruder3": {"temperature": 32.0},
        "led cavity_led": {"color_data": [[0.0, 0.0, 0.0, 1.0]]},
        "print_task_config": {"filament_type": ["PLA", "PETG", "NONE", "PLA"],
                              "filament_vendor": ["Generic", "Generic", "NONE", "Snapmaker"],
                              "filament_sub_type": ["NONE", "", "NONE", "SnapSpeed"],
                              "filament_color_rgba": ["D6001CFF", "FFFFFFFF", "FFFFFFFF", "080A0DFF"]},
    }
    status.update(changes)
    return status


def test_u1_values():
    data = parse(u1())
    assert (data.state, data.job, data.progress, data.remaining_minutes) == ("printing", "a/benchy.gcode", 25, 30)
    assert (data.layer, data.total_layers, data.bed, data.light) == (5, 50, 60.1, True)
    assert data.nozzles == {1: 220, 2: 30, 3: 31, 4: 32}
    assert [data.spools[n].name for n in "1234"] == ["Generic PLA", "Generic PETG", "", "Snapmaker PLA SnapSpeed"]
    assert data.spools["1"].color == "#D6001C" and data.spools["3"].color == ""
    data = parse(u1(webhooks={"state": "shutdown", "state_message": "MCU lost"}))
    assert (data.state, data.message) == ("failed", "MCU lost")
    data = parse({"print_stats": {"state": "standby", "filename": ""}})
    assert (data.state, data.progress, data.job, data.light) == ("idle", None, None, None)


def test_bambu_values():
    report = Report()
    assert not report.apply(b"x") and not report.apply(b"[]") and not report.apply(b'{"info":{}}')
    assert not report.apply(b'{"print":{"bed_temper":20}}')
    tray = {"id": "1", "tray_type": "PLA", "tray_sub_brands": "PLA Matte", "tray_color": "112233FF"}
    full = {"gcode_state": "RUNNING", "mc_percent": 42, "mc_remaining_time": 30, "subtask_name": "benchy",
            "layer_num": 3, "total_layer_num": 9, "nozzle_temper": 219.5, "bed_temper": 55,
            "lights_report": [{"node": "chamber_light", "mode": "on"}],
            "ams": {"ams": [{"id": "0", "tray": [{"id": "0"}, tray]}, {"id": "128", "tray": [tray]}]},
            "vt_tray": {"id": "254", "tray_type": "PETG", "tray_color": "FFFFFFFF"}}
    assert report.apply(json.dumps({"print": full}).encode())
    data = report.data()
    assert (data.state, data.job, data.progress, data.remaining_minutes) == ("printing", "benchy", 42, 30)
    assert (data.layer, data.total_layers, data.light, data.nozzles) == (3, 9, True, {1: 219.5})
    assert {slot: spool.name for slot, spool in data.spools.items()} == {
        "1.1": "", "1.2": "Bambu Lab PLA Matte", "HT1": "Bambu Lab PLA Matte", "EXT": "PETG"}
    # Only the change arrives; the rest stays.
    report.apply(b'{"print":{"mc_percent":43,"ams":{"tray_now":"1"},"print_error":50364419}}')
    data = report.data()
    assert data.progress == 43 and data.spools["1.2"].color == "#112233" and data.message == "0300-8003"
    report.apply(b'{"print":{"gcode_state":"IDLE","print_error":0}}')
    data = report.data()
    assert (data.state, data.job, data.progress, data.remaining_minutes, data.message) == ("idle",) + (None,) * 4


def test_cancelled_bambu_print_is_not_an_error():
    report = Report()

    def after(**changes):
        report.apply(json.dumps({"print": changes}).encode())
        data = report.data()
        return data.state, data.message

    assert after(gcode_state="RUNNING", print_error=0) == ("printing", None)
    after(print_error=50348044)
    assert after(gcode_state="FAILED") == ("cancelled", None)
    assert after(print_error=0) == ("cancelled", None)
    assert after(gcode_state="RUNNING") == ("printing", None)
    assert after(gcode_state="FAILED", print_error=0x03008003) == ("failed", "0300-8003")
    assert after(print_error=0) == ("failed", None)
    after(gcode_state="PREPARE")
    assert after(gcode_state="FAILED") == ("stopped", None)


async def test_bambu_is_freed_after_the_last_page(hass, hass_ws_client, freezer):
    entry = MockConfigEntry(domain=DOMAIN, title="P1S", data={
        "kind": "bambu", "host": "192.0.2.1", "serial": "TEST", "access_code": "Test1234",
        "fingerprint": "00", "model": "p1"})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    printer = entry.runtime_data.coordinator
    assert not printer.wanted

    async def later(seconds):
        freezer.tick(seconds)
        async_fire_time_changed(hass)
        await hass.async_block_till_done()

    with patch.object(printer, "_async_connect"):
        await hass.services.async_call("switch", "turn_on", {"entity_id": "switch.p1s_connection_to_the_printer"}, blocking=True)
        viewers = hass.data["monitor_ic_home_viewers"]
        page = await hass_ws_client()
        await page.send_json({"id": 5, "type": "monitor_ic_home/watch"})
        assert (await page.receive_json())["success"]
        assert viewers._open == 1
        phone = viewers.async_enter()
        await page.close()
        await hass.async_block_till_done()
        assert viewers._open == 1
        await later(200)
        assert printer.wanted  # the phone is still there
        phone()
        phone()  # a second goodbye does not count
        await later(100)
        assert printer.wanted
        phone = viewers.async_enter()  # back in time
        await later(200)
        assert printer.wanted
        await hass.services.async_call("switch", "turn_on", {"entity_id": "switch.p1s_stay_connected"}, blocking=True)
        phone()
        await later(125)
        assert printer.wanted  # wished by the person
        await hass.services.async_call("switch", "turn_off", {"entity_id": "switch.p1s_stay_connected"}, blocking=True)
        viewers.async_enter()()
        await later(125)
        assert not printer.wanted
    assert hass.states.get("switch.p1s_connection_to_the_printer").state == "off"


SPOOL = {"action": "assigned", "toolhead": 1, "brand": "Polymaker", "material": "PLA+",
         "variant": "Matte", "color": "#d6001c"}


async def test_phone_spools(hass, hass_client_no_auth):
    entry = MockConfigEntry(domain=DOMAIN, title="U1", data={
        "kind": "snapmaker_u1", "host": "192.0.2.1", "webhook_id": "abc123"})
    entry.add_to_hass(hass)
    with patch("custom_components.monitor_ic_home.snapmaker.async_read_status", return_value=u1()) as read:
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        client = await hass_client_no_auth()

        def head(number):
            return hass.states.get(f"sensor.u1_toolhead_{number}")

        assert (head(1).state, head(1).attributes["source"]) == ("Generic PLA", "printer")
        assert head(3).state == "unknown"
        for bad in ({**SPOOL, "toolhead": 5}, {**SPOOL, "uid": "04AABB"}, {**SPOOL, "color": "red"},
                    {**SPOOL, "material": " "}, {**SPOOL, "brand": "x" * 81}, {}, [], None):
            assert (await client.post("/api/webhook/abc123", json=bad)).status == 400, bad
        assert (await client.post("/api/webhook/abc123", data=b"{")).status == 400
        assert (await client.post("/api/webhook/abc123", data=b"x" * 5000)).status == 413
        assert head(1).state == "Generic PLA"
        assert await (await client.post("/api/webhook/abc123", json={"action": "test"})).text() == DOMAIN
        assert await (await client.post("/api/webhook/other", json={"action": "test"})).text() != DOMAIN
        assert (await client.post("/api/webhook/abc123", json=SPOOL)).status == 200
        assert (head(1).state, head(1).attributes["source"]) == ("Polymaker PLA+ Matte", "phone")

        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        assert head(1).state == "Polymaker PLA+ Matte"

        # U1 reports another spool, so the one from the phone is no longer right.
        config = u1()["print_task_config"]
        config["filament_type"] = ["PETG", *config["filament_type"][1:]]
        read.return_value = u1(print_task_config=config)
        await entry.runtime_data.coordinator.async_refresh()
        await hass.async_block_till_done()
        assert head(1).state == "Generic PETG"

        assert (await client.post("/api/webhook/abc123", json=SPOOL)).status == 200
        assert head(1).state == "Polymaker PLA+ Matte"
        assert (await client.post("/api/webhook/abc123", json={"action": "cleared", "toolhead": 1})).status == 200
        assert head(1).state == "Generic PETG"

        read.side_effect = TimeoutError
        await entry.runtime_data.coordinator.async_refresh()
        await hass.async_block_till_done()
        assert hass.states.get("sensor.u1_status").state == "unavailable"
        assert await hass.config_entries.async_remove(entry.entry_id)
        await hass.async_block_till_done()
