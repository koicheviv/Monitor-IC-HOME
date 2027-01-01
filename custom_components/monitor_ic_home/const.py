"""Constants for Monitor-IC-HOME."""

DOMAIN = "monitor_ic_home"

CONF_KIND = "kind"
CONF_SERIAL = "serial"
CONF_ACCESS_CODE = "access_code"
CONF_FINGERPRINT = "fingerprint"
CONF_MODEL = "model"
CONF_STAY = "stay_connected"

KIND_U1 = "snapmaker_u1"
KIND_BAMBU = "bambu"

# Bambu families with the picture camera on port 6000.
CAMERA_MODELS = ("p1", "a1")
MODELS = (*CAMERA_MODELS, "other")

STATES = ("idle", "preparing", "printing", "paused", "finished", "cancelled", "stopped", "failed", "offline")
