# Classic installation

[Back to Paperboard](../README.md)

## Classic command-line installation

The standalone installer below runs the original dashboard and manual editor. Use the Paperboard ZIP for the always-on configurator and the House layout.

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

## Configure a classic installation

Open an SSH tunnel from your computer, replacing the user and hostname with yours.

```bash
ssh -L 8080:127.0.0.1:8080 user@epaper.local "cd ~/dashboard && python3 config_server.py"
```

Keep the SSH session open and browse to `http://127.0.0.1:8080` on your computer. The classic configurator has no login and only accepts loopback access. Anyone with local access can change settings. Saved credentials appear as blank fields. Keep a field empty to preserve it, or explicitly remove it. Changes are stored in `dashboard_config.json`. Close the tunnel and stop this server after setup.

After saving, restart the service from a Pi shell.

```bash
sudo systemctl restart epaper-dashboard
```

Manual config starts from `config/dashboard_config.example.json`. Profiles define complete dashboard views, and each named region only offers widgets that fit its shape. Detailed widget setup lives in [docs/WIDGETS.md](WIDGETS.md), and visual asset guidance lives in [docs/ASSETS.md](ASSETS.md).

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
- The **Debug bundle** button builds a ZIP with software version, enabled widgets, service health and file status. Read logs locally.
