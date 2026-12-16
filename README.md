<h1 align="center">Waveshare e-Paper 10.85 Dashboard</h1>

<p align="center">
  A Raspberry Pi Zero W or Zero 2 W dashboard for the Waveshare 10.85-inch e-paper panel. It renders glanceable home, device, and usage data with local configuration and careful partial refreshes.
</p>

<p align="center">
  <a href="https://github.com/bjadda/Waveshare-ePaper-10.85-dashboard"><img alt="GitHub repository" src="https://img.shields.io/badge/GitHub-Repository-24292f?logo=github"></a>
  <a href="https://github.com/bjadda/Waveshare-ePaper-10.85-dashboard/issues"><img alt="GitHub issues" src="https://img.shields.io/github/issues/bjadda/Waveshare-ePaper-10.85-dashboard?logo=github"></a>
  <a href="https://github.com/bjadda/Waveshare-ePaper-10.85-dashboard/pulls"><img alt="GitHub pull requests" src="https://img.shields.io/github/issues-pr/bjadda/Waveshare-ePaper-10.85-dashboard?logo=github"></a>
  <a href="https://github.com/bjadda/Waveshare-ePaper-10.85-dashboard/commits/main"><img alt="Latest commit" src="https://img.shields.io/github/last-commit/bjadda/Waveshare-ePaper-10.85-dashboard?logo=github"></a>
</p>

<p align="center">
  <a href="https://github.com/bjadda/Waveshare-ePaper-10.85-dashboard"><strong>Repository</strong></a> |
  <a href="https://github.com/bjadda/Waveshare-ePaper-10.85-dashboard/issues/new"><strong>Report an issue</strong></a> |
  <a href="https://github.com/bjadda/Waveshare-ePaper-10.85-dashboard/fork"><strong>Fork</strong></a> |
  <a href="CONTRIBUTING.md"><strong>Contribute</strong></a>
</p>

| Primary dashboard | Fallback dashboard |
| --- | --- |
| <img width="1200" alt="Primary e-paper dashboard layout" src="https://github.com/user-attachments/assets/20be2eae-4a06-48e2-9ad4-efcba00dcb7f" /> | <img width="1200" alt="Fallback e-paper dashboard layout" src="https://github.com/user-attachments/assets/158d65ee-9a12-4f09-a9d3-ea66ca3055bc" /> |

## What It Does

- Runs on a Raspberry Pi Zero W or Zero 2 W with the Waveshare 10.85-inch e-paper panel.
- Uses a patched local driver for safer rectangular partial refreshes.
- Lets you choose profiles, widgets, named regions, and slot rotation through a local web configurator.
- Shows home, device, weather, usage, network, calendar, Home Assistant, GitHub, and productivity widgets.
- Keeps secrets local in ignored runtime files.
- Falls back to logs when a widget, API, or hardware refresh misbehaves.

## Install

For the original single-core Zero W, use Raspberry Pi OS Lite **32-bit**. Connect the Waveshare 10.85-inch e-Paper HAT+ to the 40-pin header with the power off. Boot the Pi and run the following as your regular user with sudo access.

```bash
curl -fsSL https://raw.githubusercontent.com/bjadda/Waveshare-ePaper-10.85-dashboard/main/install.sh -o install-dashboard.sh
bash install-dashboard.sh
```

Use `bash install-dashboard.sh --defaults` for a fresh install without prompts. The installer enables SPI, installs the core libraries from Raspberry Pi OS, creates a virtual environment and enables the `epaper-dashboard` service. Reboot if the SPI devices are not yet active.

Re-running the installer updates a clean `main` checkout at `~/dashboard` and keeps your configuration. Run it again after enabling Bambu or Roborock or adding a Gmail `token.json` to install their optional libraries.

On the original Zero W, each partial refresh resets the controller first. The Zero 2 W reuses partial mode. A stuck BUSY signal triggers a full refresh on the next cycle.

## Case And Assembly

- 3D printed case: [MakerWorld model](https://makerworld.com/en/models/2322517-epaper-dashboard-waveshare-10-85).
- Assembly video: [YouTube guide](https://youtu.be/H964RpaJvu0).

## Configure

Open an SSH tunnel from your computer, replacing the user and hostname with yours.

```bash
ssh -L 8080:127.0.0.1:8080 user@epaper.local "cd ~/dashboard && python3 config_server.py"
```

Keep the SSH session open and browse to `http://127.0.0.1:8080` on your computer. The configurator can display API credentials, so keep it bound to localhost. The configurator writes `dashboard_config.json`, including dashboard profiles and per-region widget choices.

After saving, restart the service from a Pi shell.

```bash
sudo systemctl restart epaper-dashboard
```

Manual config starts from `config/dashboard_config.example.json`. Profiles define complete dashboard views, and each named region only offers widgets that fit its shape. Detailed widget setup lives in [docs/WIDGETS.md](docs/WIDGETS.md), and visual asset guidance lives in [docs/ASSETS.md](docs/ASSETS.md).

## Run And Debug

Useful service commands:

```bash
sudo systemctl status epaper-dashboard
sudo systemctl restart epaper-dashboard
journalctl -u epaper-dashboard -f
```

When in doubt, fall back to logs:

- `journalctl -u epaper-dashboard -f` for systemd output.
- `~/dashboard/dashboard.log` for the main render loop.
- `~/dashboard/claude_monitor.log`, `~/dashboard/openai_monitor.log`, and `~/dashboard/limits.log` for usage widgets.
- For interactive sign-in, stop the service first with `sudo systemctl stop epaper-dashboard`, run `~/dashboard/.venv/bin/python ~/dashboard/main.py`, then exit with Ctrl+C and restart the service.
- Use the configurator **Debug bundle** button for a redacted zip of config shape, file status, and recent logs.

## Dashboard Ideas

![Four e-paper dashboard concept layouts for personal, work, home operations, and focus dashboards](docs/visualization-ideas.svg)

Examples of what the same slot system can support:

- Personal dayboard: weather, calendar, training, chores, commute, reminders.
- Work or IT architecture: SLOs, incidents, deploy windows, cloud spend, focus blocks.
- Home operations: network, solar or power use, sensors, NAS, printer, vacuum, backups.
- Focus and learning: timer, reading queue, habits, recovery, daily notes.

The editable visual source is [docs/visualization-ideas.svg](docs/visualization-ideas.svg).

## Project Map

| Path | Purpose |
| --- | --- |
| `main.py` | Runtime loop, data fetching, and e-paper rendering. |
| `config_server.py` | Local accessible web configurator. |
| `dashboard/` | Widget rendering, config helpers, and usage-provider scripts. |
| `config/` | Safe sample runtime config. |
| `docs/` | Widget setup, asset gallery, and references that do not need to crowd the README. |
| `lib/waveshare_epd/` | Bundled Waveshare driver with the local 10.85 partial-refresh patch. |
| `systemd/` | Service template installed by `install.sh`. |
| `tools/` | Small maintainer scripts, including the generated icon/font gallery. |

## Participate

Issues, experiments, hardware test notes, widget ideas, and small cleanup PRs are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md), and read [SECURITY.md](SECURITY.md) before posting logs, configs, or credentials.

Project credit is tracked in [CREDITS.md](CREDITS.md). The original repository is [`czuryk/Waveshare-ePaper-10.85-dashboard`](https://github.com/czuryk/Waveshare-ePaper-10.85-dashboard).
