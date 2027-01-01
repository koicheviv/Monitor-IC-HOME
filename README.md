# Monitor-IC-HOME for Home Assistant

[![Open in the Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=koicheviv&repository=Monitor-IC-HOME&category=integration)
[![Add the integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=monitor_ic_home)

Your 3D printers in Home Assistant, on the computer, on Android and on the iPhone. After the first printer is added, the page **Monitor-IC-HOME** appears in the sidebar.

![Two printers with sample data](docs/page.png)

<img src="docs/phone.png" width="300" alt="Choosing a spool on the phone, sample data">

Administrators can add more printers with **Add printer** on the page.

## What it shows

| | Snapmaker U1 | Bambu Lab P1S / P1P, A1 | Other Bambu Lab |
|---|---|---|---|
| Status, progress, remaining time, job, layers | yes | yes | yes |
| Nozzle and bed temperature | yes | yes | yes |
| Camera | yes | yes | no |
| Chamber light | yes | yes | yes |
| Spools | 4 toolheads | AMS and external | AMS and external |
| Preview of the printed file | yes | no | no |

Everything stays in the home network; no cloud account is used.

## Install

Home Assistant 2026.11 or newer:

1. Press **Open your Home Assistant** above, or open **Settings > Marketplace > Add from link** and enter `koicheviv/Monitor-IC-HOME`. Install it.
2. Restart Home Assistant.
3. Press **Add integration** above, or open **Settings > Devices & services > Add integration > Monitor-IC-HOME**.

In older versions with HACS use **Custom repositories**, type Integration.

The page can also be placed on a dashboard: add the card **Monitor-IC-HOME**, or by hand:

```yaml
type: custom:monitor-ic-home-card
device: Snapmaker U1   # optional, only this printer
```

### Bambu Lab

The IP address, the serial number and the Access Code are on the printer screen. During the setup you confirm the certificate of the printer; the Access Code is only sent to a printer with this certificate. The camera connects only while you are watching.

**The P1S accepts only about 3 connections at the same time.** Bambu Studio, Bambu Handy, Home Assistant and every phone with Monitor-IC-HOME count. Bambu Lab does not publish the exact number. Therefore Home Assistant never connects to a Bambu printer by itself: after every start it is disconnected until you press **Connect** on the page or switch on **Connection to the printer**. **Disconnect** frees the printer again, and so does leaving the page: 2 minutes after the last person has left it on all computers and phones. Switch on **Stay connected** to keep the connection, for example for notifications. To connect automatically, use an automation that switches it on.

### Snapmaker U1 spools

The U1 itself knows a general name such as Generic PLA. The Android app **Monitor-IC-HOME** reads the spool tag and can send the real brand, material, variant and color: on the phone open **Spools > menu > Home Assistant > Scan code**. To see the code again, select **Configure** on the printer.

You can also choose a spool in Home Assistant, for example on an iPhone: press **Set spool** on the page, choose toolhead, filament and color, then **Send to U1**. The list comes from the printer. Nothing is changed while it prints, and a spool that U1 recognized by its own RFID reader stays as it is. The same is available as the action `monitor_ic_home.set_spool` and as entities of the device.

From the phone Home Assistant only receives this result. This integration does not read tags and contains no tag keys.

---

A personal, non-commercial community project. Not affiliated with Snapmaker or Bambu Lab.
