# Paperboard setup

## Start here

Extract the whole ZIP into a folder on a trusted computer. Keep the files together. Windows x64 users can run **Start Dashboard.cmd**. The Windows bundle includes a private copy of Python and needs the Windows OpenSSH Client. The portable ZIP uses Python 3.10 or newer and OpenSSH. On macOS or Linux run `python3 -I start.py`. Keep the setup window open.

Use a Raspberry Pi with a Waveshare 10.85-inch e-paper HAT+ connected before powering on. The original Zero W needs Raspberry Pi OS Lite **32-bit** and 2.4 GHz Wi-Fi. For an empty card, use [Raspberry Pi Imager](https://www.raspberrypi.com/software/) once. Choose a hostname such as `epaper`, set the correct country, time zone, Wi-Fi, username and SSH authentication. Keep the default Pi OS passwordless sudo permission for that user during setup. Wait for first boot. The installer requires a networked Pi, available ports 80 and 443, and Internet access for missing packages.

1. Open the local setup page that starts automatically. Enter the Pi name or private IPv4 address, username and SSH login method. Verify the host fingerprint when asked. Enter passwords only in the terminal.
2. Choose **Install & connect** for a new installation or an update. **Connect** only opens an existing installation through SSH. Wait for the installer to confirm a fresh frame. If prompted to reboot for SPI, reboot the Pi and start the installer again.
3. In **Connections**, set your weather location and choose the data services you use. **House** and the modular profiles share a Home Assistant sensor map. Enter the server address and a dedicated token, press **Find sensors** and assign readings. If you have a compatible pre-existing local sign-in, you can keep using it. The Home Assistant widget toggle controls the original widget in the legacy layouts.
4. In **Display**, pick a profile, contrast, orientation and typeface. Try **Preview** to render the selected draft without touching the screen. In **Profiles**, choose **Rotate**, include at least two profiles, set their order and choose 1–1440 minutes per profile. **Apply changes** saves the settings. The display refreshes once a minute. A change to data services can take up to 90 seconds while the display service restarts.
5. In **Device**, set a password for phone access. Setting a password disables screen-code requests. Changing it signs out other browsers. Close the setup window when finished.

## Editable profiles

**Layout** offers 29 widgets on a 24 × 8 grid. **New** starts with a clock and open space. **Duplicate** makes an editable copy. Choose an example, then drag widgets onto empty space or replace an existing tile. Drag one tile onto another to swap them. Pull a corner to resize. Each tile needs at least 3 columns and 2 rows. Select a tile to edit its title and choose an icon from 50 options. **Auto** uses the design's icon treatment. **None** hides the icon.

Use the selection controls for precise placement, including **Swap with**. With a tile focused, arrow keys move it and Shift plus an arrow resizes it. Undo, redo and reset operate on the current draft. **Preview** uses the latest readings held on the Pi. New sensor selections start collecting after **Apply changes**. A missing reading appears as a dash or an explicit message.

| Starting profile | Source and customization example |
| --- | --- |
| At home | Connect the House sensors and weather location. Swap the analogue clock for a digital one. |
| Energy window | Use grid power and the price sensor. Add a price entity under Layout sources to override it. The chart uses hourly prices in kr/kWh or clearly labelled recorded history if available. |
| Print bench | Map both printers under House sensors. Replace a printer tile with a room sensor for workshop temperature. |
| Departure | Map battery, range, cable and charging power for the vehicle. Replace the weather strip with the current price. |
| Hour by hour | Use the saved weather location. The chart shows the next eight available hours at full size. |
| Indoor climate | Add room temperature and humidity, then map indoor air sensors such as CO₂. |
| Home lab | Add Home Assistant readings for your hosts and services. The service chart builds a rolling history from actual samples. Without mappings, the Pi reports its own vitals and connected readings. |
| Code desk | Enable GitHub and enter the first repository as owner/repository. Use a token for private access. For Codex, map percentages used for the five-hour and weekly windows or configure the existing usage integration. Pi readings appear if usage is unavailable. |
| Daily brief | Choose Home Assistant calendars or enable an ICS feed. With no upcoming events this view labels the forecast instead. |
| After dark | Try the dark ink display mode for the bedside clock and landscape. The display mode applies to every profile. |

For your own data, select **Home Assistant sensor** in the widget library and choose **Find sensors**. Search by name or entity ID. Multiple sensor tiles can show different readings. For grouped readings, open **Connections → Layout sources**. Examples use your own data once those sources are connected. The configurator does not generate sample events, prices or account usage.

In **Profiles**, choose **Rotate**. Start with **Ten designs**, **All profiles** or **Clear**, then tick the profiles to include. Move them up or down and set the shared minutes per profile. Changing the schedule starts it from the first selection. For a fixed view use **Keep on screen**. The four original profiles retain their existing controls. House uses the fixed sensor map, while Home, Work / IT and Focus still support the slot editor.

## Use a phone or another computer

On the same private network, visit `https://epaper.local/` using the Pi hostname you chose. Try its IP address if local names are unavailable. The Pi creates its own HTTPS certificate. Before trusting it, compare the SHA-256 fingerprint with the one shown by the installer or the **Device** page over SSH. Some managed browsers block self-signed certificates. The SSH launcher works independently of browser certificate trust.

Until a password is set, click **Show a code on the display**. Enter the eight digits on the physical e-paper screen after the next refresh. Each code expires in five minutes and can be used once. A signed-in session lasts up to 30 days. For a lost password use **Connect** over SSH and set a new password under **Device**. Keep this on your private network and avoid router port forwarding.

## What stays on the device

Settings and integration keys stay on the Pi. Password hashes, TLS material and session hashes are private files in `~/paperboard/keys`. Tokens and sensor information may appear in private configuration files or retained local releases. Protect the SD card. Remove a saved key using its checkbox in Connections. Revoke provider access separately if needed.

Home Assistant, GitHub, calendar feeds, direct Bambu and Last.fm have setup fields. Some providers require a first interactive login or extra dependencies. See the [widget guide](https://github.com/bjadda/Waveshare-ePaper-10.85-dashboard/blob/main/docs/WIDGETS.md). The active software lives in `~/paperboard/current`. The original checkout and previous version remain available for rollback. To revert the latest install over SSH, run `bash ~/paperboard/current/device/install-device.sh --rollback`.

The ZIP includes the dashboard source bundle. To rebuild it from a committed checkout, run `python onboard/package.py Paperboard.zip`. Use `--embed python-3.14.11-embed-amd64.zip` to include the [official Windows x64 embeddable distribution](https://www.python.org/downloads/release/python-31411/). Its license travels in `runtime/LICENSE.txt`.
