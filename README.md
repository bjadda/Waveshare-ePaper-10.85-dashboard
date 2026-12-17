# Paperboard

Design a dashboard in your browser. Let a Raspberry Pi rotate it on a 10.85-inch black-and-white e-paper screen. Start with one of 24 examples, drag tiles into place and connect your own readings.

![Daylight shows a clock and a sun path over a mountain landscape, alongside weather and room readings.](docs/paperboard/daylight.png)

**[Windows x64 installer](https://github.com/bjadda/Waveshare-ePaper-10.85-dashboard/releases/latest/download/Paperboard-Windows-x64.zip)** · **[Portable installer](https://github.com/bjadda/Waveshare-ePaper-10.85-dashboard/releases/latest/download/Paperboard.zip)** · [Setup and recovery](onboard/README.md) · [Device security](SECURITY.md)

## What you need

- Raspberry Pi Zero W or Zero 2 W with a header and the monochrome Waveshare 10.85-inch HAT+ (1360 × 480). Keep SPI0 dedicated to the display.
- Raspberry Pi OS Lite, SSH and a private local network. The original Zero W requires a 32-bit OS and 2.4 GHz Wi-Fi.
- A computer with OpenSSH. The portable installer also needs Python 3.10 or newer.

## Your first dashboard

1. With power disconnected, fit the HAT. Start the Pi, extract an installer and run **Start Dashboard.cmd** on Windows or `python3 -I start.py` with the portable download.
2. Select your Pi and choose **Install & connect**. Keep the setup window open. For phone access, use the address shown during setup and verify the certificate fingerprint. Set a device password.
3. In **Connections**, add a data source and check your readings. Choose **Add dashboard** to copy an example, then drag and resize its tiles. Choose **Readings** to link a tile to a sensor.
4. Under **Order & timing**, select the dashboards to rotate, choose the interval and press **Apply to Pi**.

### How the editor is organized

| Choose | To change |
| --- | --- |
| Profile | A saved collection of dashboards, their order and timing |
| Dashboard | The layout of one screen in that collection |
| Tile | A reading, picture or illustration on the screen |
| Style | An appearance you can link to a whole profile, apply once or override for one dashboard or tile |
| Global settings | Shared display preferences and the overnight sleep schedule |

## Make it yours

![A morning paper with three fictional headlines, a night train engraving and a QR code](docs/paperboard/paper-post.png)

**Paperboard Post** brings three headlines to your desk. In [News](docs/news.md), choose public RSS or Atom feeds and optional topics. The Pi checks them every 20 minutes. The display follows its own rotation.

![A postcard with a mountain scene and an illustrated postmark](docs/paperboard/postmark.png)

**Postmark** shows a photo from your private daily album or a mountain illustration. [Photo studio](docs/photos.md) supports a phone camera, files and individual stills from Home Assistant. Crop the scene and preview it in two tones. The album starts empty.

![A pair of robot runners at different positions on two pixel-art print courses](docs/paperboard/print-quest.png)

**Print Quest** turns actual printer progress into two robot journeys. Each machine has its own position and status.

![A harbor with build status, pull request cargo and the past week of commits](docs/paperboard/build-harbor.png)

**Build Harbor** uses GitHub to show build status, open pull requests, issues and recent commits. **Living Grove** ties foliage to indoor carbon dioxide and surrounds it with room readings.

![Living Grove places carbon dioxide inside a leafy wreath beside room conditions](docs/paperboard/living-grove.png)

Choose **Styles → Style for → Linked profile style** to share a look across current and future dashboards. Pick one dashboard for a local override. Choose **Use profile style** to rejoin it. [See how styles and templates work](docs/studio.md).

<details><summary>Explore Grove and Arcade</summary>

![Grove places four temperature readings around a tree with indoor air, energy and time along its sides.](docs/paperboard/grove.png)

**Grove** puts room conditions around one illustration. Map the room readings before applying the example.

![Arcade turns the progress of two printers into pixel-art courses.](docs/paperboard/arcade.png)

**Arcade** follows two print jobs. For two printers, connect both through Home Assistant. All images above use fictional sample readings rendered by the Pi software.

</details>

All previews use fictional data. The sample QR code points to an example address.

## What connects

| Source | Setup | Current scope in the visual editor |
| --- | --- | --- |
| Home Assistant | Sign in or supply a dedicated token | Select supported sensors, including vehicle, vacuum and printer readings |
| Bambu Lab | Local credentials or Home Assistant | One direct LAN printer or two mapped through Home Assistant |
| GitHub | Repository URL for public data, read-only token for private data | One selected repository. Device sign-in needs a configured GitHub App |
| Weather and Pi | Set a location or use local system readings | Check the location and units before applying |
| News | Connections → News | Up to six public HTTPS feeds. No subscriptions by default |
| Pictures | Connections → Photo studio | Camera, files, Home Assistant stills and an optional daily album. Private backups include photos |

In **Connections**, choose **Share template** for an anonymized copy of your active profile. **Private backup** includes pictures and labels. Review any file before sharing it. [Read about local credentials and safe upgrades.](SECURITY.md)

For a problem with your setup, [report a bug](https://github.com/bjadda/Waveshare-ePaper-10.85-dashboard/issues). For a security issue, [report privately](https://github.com/bjadda/Waveshare-ePaper-10.85-dashboard/security/advisories/new).

## Panel care

A five-minute rotation normally runs four partial minute updates and a full refresh at each dashboard switch. The partial waveform covers both halves of the panel. On an original Zero W Rev 1.1 with standard HAT+ wiring, the display service starts the two halves together. Use **Global settings → Day & night** to clear the panel to white at bedtime. [See the full schedule, hardware requirements and recovery steps.](onboard/README.md#standby-and-panel-care)

## For maintainers

| Directory | Responsibility |
| --- | --- |
| `onboard/`, `device/` | Installer, service management and rollback |
| `studio/editor/`, `studio_server.py` | Visual editor and local web API |
| `dashboard/hub*.py` | Connections, sign-in, field mapping and readings |
| `dashboard/ink_render.py`, `ink_assets/` | Native panel rendering, art, type and layouts |
| `paperboard.py`, `main.py`, `lib/waveshare_epd/` | Scheduling, runtime and display driver |
| `tests/` | Automated checks |

The classic command-line installer and legacy widgets have a separate configuration path. [Classic setup](docs/classic.md) · [Classic privacy and OAuth changes](docs/legacy-privacy.md) · [Widgets](docs/WIDGETS.md) · [Assets](docs/ASSETS.md) · [Contributing](CONTRIBUTING.md) · [Credits and original project](CREDITS.md)

## Origins and permissions

Paperboard builds on [czuryk’s Waveshare dashboard](https://github.com/czuryk/Waveshare-ePaper-10.85-dashboard). The repository has no project-wide license. [Component notices](ink_assets/LICENSES.txt) apply to their respective assets. Check permissions with the authors before redistributing code or artwork. [GitHub licensing guidance](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository)
