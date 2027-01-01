# Monitor-IC-HOME for Home Assistant

Shows 3D printers in your home network:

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

1. Open **Settings > Marketplace > Add from link**, enter `koicheviv/Monitor-IC-HOME` and install it.
2. Restart Home Assistant.
3. Open **Settings > Devices & services > Add integration > Monitor-IC-HOME**.

In older versions with HACS use **Custom repositories**, type Integration.

### Bambu Lab

The IP address, the serial number and the Access Code are on the printer screen. During the setup you confirm the certificate of the printer; the Access Code is only sent to a printer with this certificate. The camera connects only while you are watching.

### Snapmaker U1 spools

The U1 itself knows a general name such as Generic PLA. The Android app **Monitor-IC-HOME** reads the spool tag and can send the real brand, material, variant and color: on the phone open **Spools > menu > Home Assistant > Scan code**. To see the code again, select **Configure** on the printer.

Home Assistant only receives this result. This integration does not read tags and contains no tag keys.

---

A personal, non-commercial community project. Not affiliated with Snapmaker or Bambu Lab.
