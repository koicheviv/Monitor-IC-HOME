"""Adds both printers to a real, freshly started Home Assistant over its web interface."""
import json
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request

URL = "http://127.0.0.1:8123"
TOKEN = None


def call(path, data=None, form=False, raw=False):
    body = None if data is None else (urllib.parse.urlencode(data) if form else json.dumps(data)).encode()
    request = urllib.request.Request(URL + path, body)
    request.add_header("Content-Type", "application/x-www-form-urlencoded" if form else "application/json")
    if TOKEN:
        request.add_header("Authorization", "Bearer " + TOKEN)
    try:
        text = urllib.request.urlopen(request, timeout=40).read()
    except urllib.error.HTTPError as err:
        raise SystemExit(f"{path}: {err.code} {err.read()[:500]}") from err
    return text if raw else json.loads(text) if text else None


def step(flow, data):
    return call("/api/config/config_entries/flow/" + flow["flow_id"], data)


def states(part):
    found = {s["entity_id"]: s for s in call("/api/states") if part in s["entity_id"]}
    return found


for _ in range(90):
    try:
        urllib.request.urlopen(URL + "/api/onboarding", timeout=5)
        break
    except OSError:
        time.sleep(2)
client = URL + "/"
code = call("/api/onboarding/users", {"client_id": client, "name": "t", "username": "t",
                                      "password": "test-only", "language": "en"})["auth_code"]
TOKENS = call("/auth/token", {"grant_type": "authorization_code", "code": code, "client_id": client}, form=True)
TOKEN = TOKENS["access_token"]
for part in ("core_config", "analytics", "integration"):
    call("/api/onboarding/" + part, {"client_id": client, "redirect_uri": client} if part == "integration" else {})
print("Home Assistant", call("/api/config")["version"])


def start(kind):
    flow = call("/api/config/config_entries/flow", {"handler": "monitor_ic_home"})
    assert flow["type"] == "menu", flow
    return step(flow, {"next_step_id": kind})


# Snapmaker U1
flow = start("snapmaker_u1")
wrong = step(flow, {"name": "U1", "host": "127.0.0.9"})
assert wrong["errors"] == {"base": "cannot_connect"}, wrong
flow = step(flow, {"name": "U1", "host": "http://127.0.0.2/"})
assert flow["step_id"] == "phone", flow
link = flow["description_placeholders"]["link"]
assert step(flow, {})["type"] == "create_entry"
time.sleep(3)
call(urllib.parse.urlparse(link).path, {"action": "assigned", "toolhead": 1, "brand": "Creality",
                                        "material": "PLA", "variant": "Hyper", "color": "#6667AB"}, raw=True)
# Bambu P1S
values = {"name": "P1S", "model": "p1", "host": "127.0.0.3", "serial": "testserial", "access_code": "Wrong123"}
flow = step(start("bambu"), values)
assert flow["step_id"] == "certificate", flow
pin = open("/tmp/cam/pin").read().strip()
assert flow["description_placeholders"]["fingerprint"].replace(" ", "") == pin, (flow, pin)
flow = step(flow, {})
assert (flow["step_id"], flow["errors"]) == ("bambu", {"base": "wrong_access_code"}), flow
flow = step(flow, {**values, "access_code": "Test1234"})
assert flow["step_id"] == "certificate", flow
done = step(flow, {})
assert done["type"] == "create_entry", done
time.sleep(3)
SWITCH = {"entity_id": "switch.p1s_connection_to_the_printer"}
# Disconnected until somebody asks for it.
assert states("switch.p1s")[SWITCH["entity_id"]]["state"] == "off"
assert states("sensor.p1s_status")["sensor.p1s_status"]["state"] == "unavailable"
call("/api/services/switch/turn_on", SWITCH)
time.sleep(4)
for name, state in {**states(".u1_"), **states(".p1s_")}.items():
    shown = {k: v for k, v in state["attributes"].items() if k in ("brand", "material", "variant", "color", "source", "friendly_name")}
    print(name, "=", state["state"], shown)
assert states("u1_toolhead_1")["sensor.u1_toolhead_1"]["state"] == "Creality PLA Hyper"
assert states("sensor.p1s_progress")["sensor.p1s_progress"]["state"] == "42.0"
for camera in ("camera.u1_camera", "camera.p1s_camera"):
    picture = call("/api/camera_proxy/" + camera, raw=True)
    print(camera, len(picture), picture[2:4])
    assert picture[:2] == b"\xff\xd8"
print("job picture", call("/api/image_proxy/image.u1_job_picture", raw=True))
for name in ("u1", "p1s"):
    call("/api/services/light/turn_on", {"entity_id": f"light.{name}_chamber_light"})
time.sleep(3)
print({n: s["state"] for n, s in states("light.").items()})
assert states("light.u1")["light.u1_chamber_light"]["state"] == "on"
subprocess.run(["python3", "tests/page.py", json.dumps(TOKENS)], check=True)
assert states("switch.p1s_conn")[SWITCH["entity_id"]]["state"] == "on"
time.sleep(128)
print("2 minutes after the page:", states("switch.p1s_conn")[SWITCH["entity_id"]]["state"], states("sensor.p1s_status")["sensor.p1s_status"]["state"])
assert states("switch.p1s_conn")[SWITCH["entity_id"]]["state"] == "off"
call("/api/services/switch/turn_on", SWITCH)
time.sleep(4)
# A spool is chosen in Home Assistant.
print({n: (s["state"], s["attributes"]["options"]) for n, s in states("select.u1").items()})


def act(service, data, wanted=True):
    request = urllib.request.Request(f"{URL}/api/services/{service}", json.dumps(data).encode(),
                                     {"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json"})
    try:
        urllib.request.urlopen(request, timeout=40).read()
        assert wanted, (service, data)
    except urllib.error.HTTPError as err:
        print("refused:", err.code, err.read()[:200])
        assert not wanted, (service, data)


SEND = {"entity_id": "button.u1_set_spool_send_to_u1"}
act("button/press", SEND, False)
for key, option in (("toolhead", "1"), ("filament", "Snapmaker PLA SnapSpeed"), ("color", "red")):
    act("select/select_option", {"entity_id": f"select.u1_set_spool_{key}", "option": option})
act("button/press", SEND, False)  # it is printing
assert states("u1_toolhead_1")["sensor.u1_toolhead_1"]["state"] == "Creality PLA Hyper"
urllib.request.urlopen("http://127.0.0.2:7125/stop").read()
act("button/press", SEND)
time.sleep(2)
head = states("u1_toolhead_1")["sensor.u1_toolhead_1"]
print(head["state"], head["attributes"])
assert (head["state"], head["attributes"]["color"]) == ("Snapmaker PLA SnapSpeed", "#D6001C")
SET = {"filament": "Generic PLA", "color": [1, 2, 255]}
act("monitor_ic_home/set_spool", {"entity_id": "sensor.u1_toolhead_2", **SET})
act("monitor_ic_home/set_spool", {"entity_id": "sensor.u1_toolhead_4", **SET}, False)  # official
act("monitor_ic_home/set_spool", {"entity_id": "sensor.u1_bed", **SET}, False)
act("monitor_ic_home/set_spool", {"entity_id": "sensor.u1_toolhead_2", **SET, "filament": 'PLA" X="1'}, False)
time.sleep(2)
assert states("u1_toolhead_2")["sensor.u1_toolhead_2"]["attributes"]["color"] == "#0102FF"
assert states("u1_toolhead_4")["sensor.u1_toolhead_4"]["attributes"]["color"] == "#6667AB"
# The printer is switched off and on again.
subprocess.run(["sudo", "pkill", "-x", "mosquitto"], check=True)
time.sleep(4)
assert states("sensor.p1s_status")["sensor.p1s_status"]["state"] == "unavailable"
subprocess.run(["sudo", "sh", "-c", "nohup mosquitto -c /etc/mosquitto/mosquitto.conf -v >> /tmp/cam/m.log 2>&1 &"], check=True)
for _ in range(75):
    time.sleep(2)
    if states("sensor.p1s_status")["sensor.p1s_status"]["state"] == "printing":
        break
else:
    raise SystemExit("P1S did not come back")
# The printer is freed for the phone and taken back.
call("/api/camera_proxy/camera.p1s_camera", raw=True)
act("switch/turn_off", SWITCH)
time.sleep(2)
log = subprocess.run("sudo ss -tnp | grep -E '127.0.0.3:(8883|6000)' | grep -i python", shell=True, capture_output=True, text=True).stdout
print("connections while off:", repr(log))
assert states("sensor.p1s_status")["sensor.p1s_status"]["state"] == "unavailable"
ours = [line for line in log.splitlines() if line.split()[4].startswith("127.0.0.3:")]
assert not ours, ours
p1s = next(e for e in call("/api/config/config_entries/entry") if e["title"] == "P1S")
act("switch/turn_on", SWITCH)
time.sleep(4)
assert states("sensor.p1s_status")["sensor.p1s_status"]["state"] == "printing"
subprocess.run(["docker", "restart", "ha"], check=True, capture_output=True)
for _ in range(60):
    time.sleep(2)
    try:
        if states("switch.p1s"):
            break
    except (OSError, SystemExit):
        pass
time.sleep(3)
print("after a restart:", states("switch.p1s")[SWITCH["entity_id"]]["state"], states("sensor.p1s_status")["sensor.p1s_status"]["state"])
assert states("switch.p1s")[SWITCH["entity_id"]]["state"] == "off"
assert "3 connections" in states("switch.p1s")[SWITCH["entity_id"]]["attributes"]["note"]
act("switch/turn_on", SWITCH)
time.sleep(4)
assert states("sensor.p1s_status")["sensor.p1s_status"]["state"] == "printing"
entries = [e for e in call("/api/config/config_entries/entry") if e["domain"] == "monitor_ic_home"]
for entry in entries:
    print("reload", entry["title"], call(f"/api/config/config_entries/entry/{entry['entry_id']}/reload", {}))
    request = urllib.request.Request(f"{URL}/api/config/config_entries/entry/{entry['entry_id']}", method="DELETE",
                                     headers={"Authorization": "Bearer " + TOKEN})
    urllib.request.urlopen(request, timeout=40)
assert not states(".u1_") and not states(".p1s_")
print("LIVE OK")
