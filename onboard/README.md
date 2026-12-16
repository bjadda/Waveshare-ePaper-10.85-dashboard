# Paperboard setup

## Start here

Extract the whole ZIP into a folder on a trusted computer. Keep the files together. Windows x64 users can run **Start Dashboard.cmd**. The Windows bundle includes a private copy of Python and needs the Windows OpenSSH Client. The portable ZIP uses Python 3.10 or newer and OpenSSH. On macOS or Linux run `python3 -I start.py`. Keep the setup window open.

Use a Raspberry Pi with a Waveshare 10.85-inch e-paper HAT+ connected before powering on. The original Zero W needs Raspberry Pi OS Lite **32-bit** and 2.4 GHz Wi-Fi. For an empty card, use [Raspberry Pi Imager](https://www.raspberrypi.com/software/) once. Choose a hostname such as `epaper`, set the correct country, time zone, Wi-Fi, username and SSH authentication. Keep the default Pi OS passwordless sudo permission for that user during setup. Wait for first boot. The installer requires a networked Pi, available ports 80 and 443, and Internet access for missing packages.

1. Open the local setup page that starts automatically. Enter the Pi name or private IPv4 address, username and SSH login method. Verify the host fingerprint when asked. Enter passwords only in the terminal.
2. Choose **Install & connect** for a new installation or an update. **Connect** only opens an existing installation through SSH. Wait for the installer to confirm a fresh frame. If prompted to reboot for SPI, reboot the Pi and start the installer again.
3. In **Connections**, set your weather location and choose the data services you use. The **House** layout uses a Home Assistant sensor map. Enter the server address and a dedicated token, press **Find sensors** and assign readings. The main Home Assistant widget toggle applies to the other layouts. If you have a compatible pre-existing local sign-in, you can keep using it.
4. In **Display**, pick a profile, contrast, orientation and typeface. Try **Preview** to render the selected draft without touching the screen. In **Profiles**, choose **Rotate**, include at least two profiles, set their order and choose 1–1440 minutes per profile. **Apply changes** saves the settings. The display refreshes once a minute. A change to data services can take up to 90 seconds while the display service restarts.
5. In **Device**, set a password for phone access. Setting a password disables screen-code requests. Changing it signs out other browsers. Close the setup window when finished.

## Use a phone or another computer

On the same private network, visit `https://epaper.local/` using the Pi hostname you chose. Try its IP address if local names are unavailable. The Pi creates its own HTTPS certificate. Before trusting it, compare the SHA-256 fingerprint with the one shown by the installer or the **Device** page over SSH. Some managed browsers block self-signed certificates. The SSH launcher works independently of browser certificate trust.

Until a password is set, click **Show a code on the display**. Enter the eight digits on the physical e-paper screen after the next refresh. Each code expires in five minutes and can be used once. A signed-in session lasts up to 30 days. For a lost password use **Connect** over SSH and set a new password under **Device**. Keep this on your private network and avoid router port forwarding.

## What stays on the device

Settings and integration keys stay on the Pi. Password hashes, TLS material and session hashes are private files in `~/paperboard/keys`. Tokens and sensor information may appear in private configuration files or retained local releases. Protect the SD card. Remove a saved key using its checkbox in Connections. Revoke provider access separately if needed.

Home Assistant, GitHub, calendar feeds, direct Bambu and Last.fm have setup fields. Some providers require a first interactive login or extra dependencies. See the [widget guide](https://github.com/bjadda/Waveshare-ePaper-10.85-dashboard/blob/main/docs/WIDGETS.md). The active software lives in `~/paperboard/current`. The original checkout and previous version remain available for rollback. To revert the latest install over SSH, run `bash ~/paperboard/current/device/install-device.sh --rollback`.

The ZIP includes the dashboard source bundle. To rebuild it from a committed checkout, run `python onboard/package.py Paperboard.zip`. Use `--embed python-3.14.11-embed-amd64.zip` to include the [official Windows x64 embeddable distribution](https://www.python.org/downloads/release/python-31411/). Its license travels in `runtime/LICENSE.txt`.
