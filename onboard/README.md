# Paperboard setup

## Start here

Extract the whole ZIP into a folder on a trusted computer. Keep the files together. Windows x64 users can run **Start Dashboard.cmd**. The Windows bundle includes a private copy of Python and needs the Windows OpenSSH Client. The portable ZIP uses Python 3.10 or newer and OpenSSH. On macOS or Linux run `python3 -I start.py`. Keep the setup window open.

Use a Raspberry Pi with a Waveshare 10.85-inch e-paper HAT+ connected before powering on. The original Zero W needs Raspberry Pi OS Lite **32-bit** and 2.4 GHz Wi-Fi. For an empty card, use [Raspberry Pi Imager](https://www.raspberrypi.com/software/) once. Choose a hostname such as `epaper`, set the correct country, time zone, Wi-Fi, username and SSH authentication. Keep the default Pi OS passwordless sudo permission for that user during setup. Wait for first boot. The installer requires a networked Pi, available ports 80 and 443, and Internet access for missing packages.

1. Open the local setup page that starts automatically. Enter the Pi name or private IPv4 address, username and SSH login method. Verify the host fingerprint when asked. Enter passwords only in the terminal.
2. Choose **Install & connect** for a new installation or an update. **Connect** only opens an existing installation through SSH. Wait for the installer to confirm a fresh frame. If prompted to reboot for SPI, reboot the Pi and start the installer again.
3. The visual editor opens on the Pi. Start with **Connections**. On a phone, tap **Menu → Connections**. Upgrades keep the existing layout running until you choose **Apply to Pi**.
4. Connect your services below. Open **Data library** to check values, units and freshness. **Suggested dashboards** offers layouts based on available readings. A new profile can also start with any of 19 examples under **Add dashboard**.
5. Select a tile and choose **Readings** to display up to eight values with individual sizes and labels. **Order & timing** sets rotation, with optional durations per dashboard from 1 to 1,440 minutes. **Global settings** covers shared sizing and the day/night schedule. **Apply to Pi** saves all profiles and activates the selected profile. The display refreshes once per minute with the browser closed.
6. Set a unique password under **Connections → Device & classic settings → Device**. This disables screen-code requests, signs out other browsers and enables password confirmation for Home Assistant cameras. Close the installer when finished.

## Integration Hub

- **Home Assistant** — Use the Pi’s existing sign-in when available. Otherwise enter the server address and sign in on Home Assistant’s page. Use a dedicated non-administrator identity. Authorizing an account gives Paperboard that account’s permissions. Selecting readings controls display and collection only. A dedicated long-lived token is also supported. Use HTTPS for remote servers. The Pi needs a trusted certificate for HTTPS.
- **Find sensors** — Search the device list and review matches. **Select confident matches** selects unique suggestions in the current filter. Assign a field manually to change its meaning or choose **My sensors** for another reading. Rename printers and the vehicle under **Device names**. **Save readings** updates every visual profile. Legacy House assignments provide initial defaults. You can save up to 96 overrides.
- **Bambu Lab** — Use the [community Home Assistant integration](https://github.com/greghesp/ha-bambulab) to connect two printers. Alternatively use **Direct LAN connection** for one compatible printer. Enter its IP, serial and LAN code on your own Pi. Paperboard checks the printer certificate and requests a read-only status report. Use HA if the printer does not support this method.
- **Roborock** — Add the [Roborock integration](https://www.home-assistant.io/integrations/roborock/) in Home Assistant, then choose **Roborock → Find vacuum**. Select cleaning, battery or maintenance sensors. A cleaning dashboard becomes available in **Suggested dashboards**. The legacy terminal session is separate.
- **GitHub** — Paste a public repository URL or owner/repository. For private repositories use the guided fine-grained token link, select only the intended repository and grant read access to Contents, Issues, Pull requests and Actions. When a GitHub App is configured, device sign-in and a repository picker are available. Visual dashboards follow the first configured repository. Statistics, reviews and workflow results depend on permissions and availability.
- **Weather** — Use your phone or Home Assistant to choose approximate coordinates, or enter them manually. Save to request an Open-Meteo forecast. Calendar entities and other HA devices are available in sensor discovery. Existing calendar feeds and additional integrations are under **Device & classic settings**.

The Pi collects home and system readings about once per minute. GitHub and weather refresh roughly every 15 minutes. Changes that restart the collector may take up to 90 seconds. Missing readings show dashes. Check **Connections** for stale or disconnected services. Reconnect there or remove the saved credential. Disconnecting a previously paired Home Assistant helper only unlinks it. Revoke provider access separately when retiring a Pi.

In **Connections**, choose **Share template** to send one profile with generic names, built-in artwork and default timing. Personal photos, custom sensor IDs and schedules are omitted. Inspect the file before sharing. **Import profiles** adds a shared template as a new profile, keeping your existing dashboards and global settings. Relink custom readings and choose the timing before applying.

Use **Private backup** to transfer all profiles, including photos, labels and schedules. Keep the file private. Importing a backup replaces the browser draft after confirmation. Earlier editable Paperboard HTML exports are accepted. Only project data is read from them. The Pi keeps the current rotation until you apply. Offline canvas previews can differ from the Pi. Screenshots include visible readings.

### Test a rotation

After setup, include at least two dashboards in the active profile and choose **Apply to Pi → Apply with 2-minute quick test**. The Pi saves your profiles, then advances every 10 seconds for two minutes, even if you close the browser. It restarts at the first dashboard using the saved durations. Applying normally also ends a test early. Full refreshes at the start, midpoint and end help clear residual ink. Data collection continues on its regular schedule. Reserve the short test for checking layouts.

### Overnight sleep

Open **Global settings → Overnight sleep** and set **Sleep at** and **Wake at**. Save settings and choose **Apply to Pi**. The switch starts off. The Pi uses its own local time zone, shown alongside the controls. Pick different times. An interval can cross midnight. The schedule is shared across the saved profiles and stays active when you switch to the classic display. It takes priority over dark mode and rotation tests.

At bedtime the controller clears to white once, switches off the drive rails, enters deep sleep and drops the HAT power line. The Pi and editor stay online. The display process checks the clock and saved configuration throughout the night, including after a restart or clock correction. In the morning it restores the dashboard due in the active rotation with a full refresh. A daylight-saving time skipped in spring advances to the next valid minute. A repeated time in autumn uses the first occurrence.

To wake early, disable overnight sleep and apply from a signed-in browser or the SSH launcher. A configured password also works while sleeping. The screen cannot show pairing codes while asleep. Use a working time source on the Pi, especially after power loss on boards without a battery-backed clock. If the Pi loses power before bedtime, the last picture stays visible. Scheduled blanking cannot guarantee privacy.

### Standby and panel care

Paperboard switches off the display drive voltages after each transfer. The ink remains visible while the Pi stays online. **Connections** reports the last successful refresh type and standby time. This confirms the command and the controller's ready signal. A voltage measurement requires hardware.

For normal use, set the rotation to five minutes or longer. Dashboard changes use a full waveform, which flashes briefly. The clock updates once a minute, with up to five partial refreshes in a row. These are Paperboard defaults. The [Waveshare manual](https://www.waveshare.com/wiki/10.85inch_e-Paper_HAT%2B_Manual) recommends full refreshes after several partial updates, switching the panel off between updates and clearing to white before extended storage. Its FAQ exempts partial-capable displays from the general three-minute interval.

Paperboard splits the black-and-white frame from (0, 0) to (1360, 480), exclusive of the end coordinates, at x = 680. After BUSY releases, both old-image buffers are synchronized before the [power-off command](https://files.waveshare.com/wiki/10.85inch_e-Paper_HAT%2B/10.85inch_e-Paper.pdf#page=20). Each controller keeps its 85 bytes per row in standby. The original Zero W reinitializes partial mode before every partial update. Other supported Pis use power-on between partials. A transfer fault releases HAT power and forces a full refresh on retry.

On a five-minute rotation, expect four partial minute updates, then a full refresh as the dashboard changes. On a longer hold the next update after five consecutive partials uses a full waveform. The full refresh helps clear ghosting. The partial waveform still covers the whole 1360 × 480 panel.

#### Synchronized refresh

Paperboard starts both halves with one shared refresh command on the original Pi Zero W Rev 1.1 with standard HAT+ wiring. This helps thin lines meet at the center. Full refreshes, partial updates and white clears use the same trigger. The driver still writes each half's own image separately.

Keep SPI0 dedicated to the HAT. The display service checks for the two standard spidev endpoints and GPIO chip selects on BCM8 and BCM7. With access to `/dev/gpiomem`, it asserts both selects together, sends one `0x12` through SPI0.0 and releases the selects. If the service is killed mid-command, the independent stop hook switches off the HAT before releasing the interrupted selects. Paperboard checks for an unfinished transfer again before restoring power.

The Zero 2 W, standalone scripts and unsupported setups retain separate triggers. To opt out, set `Environment=PAPERBOARD_SYNC_REFRESH=0` in the display service's systemd override and restart it. The local frame status in `/run/epaper-house/last.json` reports `refreshTrigger` as `synchronized` or `separate` after a successful dashboard update.

### If a refresh fails

The display driver checks that BUSY goes low and then releases during a refresh. The transfer timeout is 30 seconds for a partial refresh and 35 seconds for a full refresh or clear. A fault drops the HAT power line before closing SPI. The display retries with a full initialization after one minute, three minutes, then fifteen minutes for continued failures.

The installer configures a separate [systemd service watchdog](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html#WatchdogSec=) for the display loop. If the process stops making progress for 60 seconds, systemd terminates it, attempts to pull the HAT power line low and restarts the display service. The stop hook uses BCM18 on the supported Zero boards with the Waveshare 10.85-inch black-and-white HAT+. Keep that pin dedicated to the display. No host reboot or independent electrical cutoff is configured. These software timeouts are recovery choices, not manufacturer's damage thresholds.

If the controller repeatedly fails, shut down the Pi and disconnect power before inspecting the cable or HAT. A frozen operating system, defective power switch, or failed supply can defeat software protection. Use an independent hardware cutoff if a guaranteed maximum on-time is required.

## Optional GitHub App for distributors

Register a GitHub App with device flow enabled and the read permissions above. Install it on the desired repositories. Store the **public client ID** in `~/paperboard/keys/github-client-id` on the Pi, readable only by the display user. Reload Connections. App installation and user authorization are separate. Device flow renews tokens on the Pi. Keep app private keys and shared client secrets out of installers. See [GitHub device flow](https://docs.github.com/en/apps/creating-github-apps/writing-code-for-a-github-app/building-a-cli-with-a-github-app) and [token renewal](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/refreshing-user-access-tokens).

## Visual dashboards and styles

Open **Add dashboard** to try Paperboard Post, Postmark, Living Grove, Print Quest or Build Harbor. Each is a movable tile. Connect services under **Connections**. A new dashboard joins the selected profile in the browser draft. Choose **Order & timing** to edit its place, then **Apply to Pi** to activate it.

**Styles → Style for → Linked profile style** sets a default for this profile. A new dashboard follows that style. Styling a dashboard separately gives it an override. **Use profile style** resets it. Tile overrides remain independent. Choose **All dashboards once** to apply a single appearance across the profile and stop linking. Global dark mode and panel sleep take precedence.

**Connections → News** accepts up to six public HTTPS RSS or Atom feeds. Choose a preset or paste one URL per line. The optional topic field accepts comma-separated words. Save and allow a minute or two for the first sample. Each feed refreshes about every 20 minutes. Cached headlines expire after six hours. Choose **Disconnect news** to clear subscriptions.

**Connections → Photo studio** accepts a picture from a file, a compatible phone camera or a Home Assistant camera you select. Choose a crop, zoom and exposure. Check **Include in Daily album** for photos you want Postmark to show. Add the result to Mine, then apply the project to the Pi. Previously saved photos keep their original appearance and album choices. Review the display before sharing a room or screenshot.

## Editable profiles

The following controls describe the classic editor under **Connections → Device & classic settings**. Choose **Use classic display** in the Integration Hub to show those layouts again. Your saved visual profiles stay on the Pi.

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

Until a password is set, click **Show a code on the display**. Enter the eight digits on the physical e-paper screen after the next refresh. Each code expires in five minutes and can be used once. This gives 15 minutes to set a password. After upgrading, you may need a new code. Password sign-ins last up to 30 days. On the LAN, confirm your password again before browsing or taking Home Assistant stills. Camera confirmation lasts five minutes in that browser. For a lost password use **Connect** over SSH and set a new password under **Device**. Keep this on your private network and avoid router port forwarding.

## What stays on the device

Settings and integration keys stay on the Pi. Password hashes, TLS material and session hashes are private files in `~/paperboard/keys`. Tokens and sensor information may appear in private configuration files or retained local releases. Protect the SD card. Remove a saved key from the corresponding service in Connections. Revoke provider access separately if needed.

Home Assistant, GitHub, calendar feeds, direct Bambu and Last.fm have setup fields. Some providers require a first interactive login or extra dependencies. See the [widget guide](https://github.com/bjadda/Waveshare-ePaper-10.85-dashboard/blob/main/docs/WIDGETS.md). The active software lives in `~/paperboard/current`. The original checkout and previous version remain available for rollback. To revert the latest install over SSH, run `bash ~/paperboard/current/device/install-device.sh --rollback`.

The ZIP includes the dashboard source bundle. To build editor files for local development, run `python studio/editor/build.py`. The installer does this on the Pi. To rebuild it from a committed checkout, run `python onboard/package.py Paperboard.zip`. Use `--embed python-3.14.11-embed-amd64.zip` to include the [official Windows x64 embeddable distribution](https://www.python.org/downloads/release/python-31411/). Its license travels in `runtime/LICENSE.txt`.
