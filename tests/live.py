"""Adds Spool Loader to a real, freshly started Home Assistant over its web interface."""
import json
import sys
import time
import urllib.parse
import urllib.request

URL = "http://127.0.0.1:8123"


def call(path, data=None, token=None, form=False):
    body = None if data is None else (urllib.parse.urlencode(data) if form else json.dumps(data)).encode()
    request = urllib.request.Request(URL + path, body)
    request.add_header("Content-Type", "application/x-www-form-urlencoded" if form else "application/json")
    if token:
        request.add_header("Authorization", "Bearer " + token)
    text = urllib.request.urlopen(request, timeout=20).read()
    return json.loads(text) if text else None


for _ in range(90):
    try:
        call("/api/onboarding")
        break
    except Exception:
        time.sleep(2)
client = URL + "/"
code = call("/api/onboarding/users", {"client_id": client, "name": "t", "username": "t",
                                      "password": "test-only", "language": "en"})["auth_code"]
token = call("/auth/token", {"grant_type": "authorization_code", "code": code, "client_id": client}, form=True)["access_token"]
print("Home Assistant", call("/api/config", token=token)["version"])
flow = call("/api/config/config_entries/flow", {"handler": "spool_loader"}, token)
flow = call("/api/config/config_entries/flow/" + flow["flow_id"], {"name": "Snapmaker U1"}, token)
link = flow["description_placeholders"]["link"]
print("step", flow["step_id"], "| code field", [f["name"] for f in flow["data_schema"]], "| link", link.rsplit("/", 1)[0])
done = call("/api/config/config_entries/flow/" + flow["flow_id"], {}, token)
assert done["type"] == "create_entry", done
time.sleep(2)
call(urllib.parse.urlparse(link).path, {"action": "assigned", "toolhead": 1, "brand": "Creality",
                                        "material": "PLA", "variant": "Hyper", "color": "#6667AB"})
time.sleep(1)
heads = [s for s in call("/api/states", token=token) if "toolhead" in s["entity_id"]]
for state in heads:
    print(state["entity_id"], "=", state["state"], state["attributes"])
sys.exit(0 if len(heads) == 4 and heads[0]["state"] == "Creality PLA Hyper" else 1)
