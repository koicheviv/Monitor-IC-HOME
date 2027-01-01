# Spool Loader for Home Assistant

Shows which filament spool is on each toolhead of a Snapmaker U1.

The spool is read by the **Spool Loader NFC** phone app. Home Assistant only receives the finished result: toolhead, brand, material, variant and color. This integration does not read tags and contains no tag keys.

## Install

1. In Home Assistant open **Settings > Marketplace > Add from link** (in HACS: **Custom repositories**, type Integration).
2. Enter `koicheviv/spool-loader-homeassistant` and install it.
3. Restart Home Assistant.
4. Open **Settings > Devices & services > Add integration > Spool Loader**.
5. Scan the shown code with the phone that has Spool Loader.

The phone and Home Assistant must be in the same home network. To connect another phone, open the integration and select **Configure**.

This is a personal, non-commercial community project. It is not affiliated with Snapmaker.
