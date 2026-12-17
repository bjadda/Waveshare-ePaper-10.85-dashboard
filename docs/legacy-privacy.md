# Privacy in the classic dashboard

Existing device settings take precedence over installation defaults. A fresh
installation has no printer address or vacuum account. Both location values
start at zero, which keeps location-based weather requests off. Choose an
approximate location in the editor when you want a forecast.

## Optional Antigravity widget

This legacy module now requires a client you control. It is disabled without
both environment variables below. Previous versions bundled a shared OAuth
client. Do not copy that credential into a new installation.

- `PAPERBOARD_ANTIGRAVITY_CLIENT_ID`
- `PAPERBOARD_ANTIGRAVITY_CLIENT_SECRET`

Use a client authorized for the provider and its quota endpoints. The
terminal flow expects the redirect URL `http://127.0.0.1:8080/callback`.
Provide the variables privately to both the interactive setup process and
the display service. A user-only environment file outside the checkout,
referenced by a local systemd service override, is one option. Keep it out
of exports, logs, screenshots and Git. Do not paste any credentials into an
issue or a chat.

A previous refresh token can be tied to a different client. To authorize
a different client, keep a protected backup of `antigravity_creds.json`
outside the installation directory and move the old file there before
running the interactive setup again. The update leaves existing token files
in place. If the provider does not allow this client, leave the widget off.

## Device information

- Classic Bambu status starts MQTT only. Code deliberately requesting the
  camera can call `Printer.connect(camera=True)` or `camera_start()` separately.
- Classic electricity readings preserve their sensor currency and normalize
  energy denominators to kWh. No currency exchange takes place. Older mappings
  without units retain the old kr/kWh convention. Set an explicit sensor unit
  for other currencies.
- Run the classic editor on loopback over SSH. It can display saved credentials.
  Use the authenticated Paperboard editor for network access.
- A classic debug ZIP includes software, service, selected widget and file
  status information. Raw logs and personal configuration stay on the Pi.
  Review diagnostics before sharing them.
