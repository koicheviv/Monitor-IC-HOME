"""The whole way: setup, messages from the phone, restart and removal."""

from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_WEBHOOK_ID
from homeassistant.data_entry_flow import FlowResultType

DOMAIN = "spool_loader"


async def add(hass):
    hass.config.internal_url = "http://192.168.1.10:8123"
    form = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    form = await hass.config_entries.flow.async_configure(form["flow_id"], {"name": "U1"})
    assert form["step_id"] == "phone"
    link = form["description_placeholders"]["link"]
    assert link.startswith("http://192.168.1.10:8123/api/webhook/")
    done = await hass.config_entries.flow.async_configure(form["flow_id"], {})
    assert done["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    entry = done["result"]
    assert link.endswith(entry.data[CONF_WEBHOOK_ID])
    return entry, "/api/webhook/" + entry.data[CONF_WEBHOOK_ID]


SPOOL = {"action": "assigned", "toolhead": 2, "brand": "Polymaker", "material": "PLA",
         "variant": "Matte", "color": "#d6001c"}


async def test_spool_is_shown_kept_and_cleared(hass, hass_client_no_auth):
    entry, path = await add(hass)
    client = await hass_client_no_auth()
    ids = [s.entity_id for s in hass.states.async_all("sensor")]
    assert ids == [f"sensor.u1_toolhead_{n}" for n in range(1, 5)]
    assert (await client.post(path, json={"action": "test"})).status == 200
    assert (await client.post(path, json=SPOOL)).status == 200
    await hass.async_block_till_done()
    state = hass.states.get("sensor.u1_toolhead_2")
    assert state.state == "Polymaker PLA Matte"
    assert state.attributes["color"] == "#D6001C"
    assert state.attributes["assigned_at"]
    assert hass.states.get("sensor.u1_toolhead_1").state == "unknown"

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.u1_toolhead_2").state == "Polymaker PLA Matte"

    assert (await client.post(path, json={"action": "cleared", "toolhead": 2})).status == 200
    await hass.async_block_till_done()
    assert hass.states.get("sensor.u1_toolhead_2").state == "unknown"


async def test_wrong_messages_are_refused(hass, hass_client_no_auth):
    _, path = await add(hass)
    client = await hass_client_no_auth()
    for bad in ({**SPOOL, "toolhead": 5}, {**SPOOL, "uid": "04AABB"}, {**SPOOL, "color": "red"},
                {**SPOOL, "material": " "}, {**SPOOL, "brand": "x" * 81}, {}, [], None):
        assert (await client.post(path, json=bad)).status == 400, bad
    assert (await client.post(path, data=b"{")).status == 400
    assert (await client.post(path, data=b"x" * 5000)).status == 413
    assert all(s.state == "unknown" for s in hass.states.async_all("sensor"))


async def test_code_can_be_shown_again_and_entry_removed(hass, hass_storage):
    entry, path = await add(hass)
    form = await hass.config_entries.options.async_init(entry.entry_id)
    assert form["description_placeholders"]["link"].endswith(path)
    done = await hass.config_entries.options.async_configure(form["flow_id"], {})
    assert done["type"] is FlowResultType.CREATE_ENTRY
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert not hass.states.async_all("sensor")
