# Security Policy

This project is designed for a personal Raspberry Pi on a trusted local network. It is not hardened as an internet-facing application.

## Supported Branch

Security fixes are accepted for the `main` branch.

## Reporting A Vulnerability

Please do not open a public issue with exploit details, tokens, API keys, OAuth callback URLs, local emails, printer access codes, or private logs.

Use GitHub private vulnerability reporting if it is available for this repository. If it is not available, open a minimal public issue that says security contact is needed, without technical details or secrets.

Helpful private report details:

- Affected file or feature.
- Steps to reproduce.
- Expected impact.
- Whether the issue requires local network access, Pi shell access, or a malicious config.
- Relevant logs with secrets removed.

## Local Secrets

The dashboard may create local runtime files such as:

- `dashboard_config.json`
- `config.env`
- `*_creds.json`
- `*_token.json`
- `credentials.json`
- `token.json`
- `strava_token.json`
- `roborock_session.pkl`
- `openai_usage.json`
- `usage.json`
- `limits.json`
- `*.log`
- Home Assistant and GitHub tokens saved inside `dashboard_config.json`

These files are ignored by git and should stay local to the Pi. Review logs before sharing them, because provider errors can include account identifiers or request details. The configurator debug bundle redacts obvious token and key fields, but still review it before attaching it to an issue.

## Paperboard web configurator

Paperboard uses a private-network HTTPS listener and a separate SSH-only loopback interface on the Pi. Port 80 redirects to HTTPS. Installation creates an individual certificate and private key. Verify the SHA-256 fingerprint against the installer terminal or the Device page via the SSH launcher. Never expose the service to the internet or forward it through a public proxy.

Anyone able to see the physical panel and reach the Pi can pair until a password is configured. Set a password immediately for shared spaces. The authenticated editor grants configuration access to the whole device. A password change revokes browser sessions. The local SSH launcher grants configuration access to users who can log into the Pi, including password reset.

Protect the entire SD card, including `~/paperboard/keys`, retained releases, local sign-in files and previous installations. Tokens remain on the device. Use dedicated accounts and revoke access if the device is lost. Use only installer ZIPs from a trusted source. Updates run as the normal Pi account with sudo access for packages and service installation.

## Classic web configurator

`config_server.py` has no login system. Run it only on a trusted LAN, preferably only while configuring the dashboard. Its debug bundle endpoint is intended for local troubleshooting and should not be exposed publicly.

Safer default:

```bash
python3 config_server.py --host 127.0.0.1 --port 8080
```

Convenient LAN mode:

```bash
python3 config_server.py --host 0.0.0.0 --port 8080
```

Use LAN mode only when the network is trusted. Do not expose the configurator through port forwarding or a public reverse proxy.

## OAuth And API Integrations

Some widgets use OAuth tokens or provider API keys. Keep these points in mind:

- First-run auth flows may print URLs containing short-lived authorization codes.
- Saved token files should be treated like passwords.
- The OpenAI/Codex widget can reuse local Codex CLI auth or an OpenAI Admin API key.
- The optional Antigravity helper needs a locally configured OAuth client. Avoid publishing client credentials, refresh tokens or error response bodies.
- If a token is accidentally shared, revoke it with the provider and delete the local token file before re-authenticating.

## Sharing and upgrade checks

The optional [Home Assistant still picker](docs/camera.md) uses the permissions of the connected account. Anyone who can sign in to this editor can request a still from a camera that account can access. Grant only the permissions you intend to share. Capturing a still requires explicit selection and a separate request. The daily album is opt-in for each picture.

The [news reader](docs/news.md) only polls feeds you save. Use public HTTPS subscriptions. Keep private subscription links, credentials and personal data out of feed URLs. Publishers see requests from your network.

Choose **Share template** to export one profile with generic labels, public field roles, built-in pictures and default timing. Camera images, account settings, photos, saved names, custom sensor IDs and overnight schedules stay out of this file. The layout can still indicate the kinds of devices you own. Review it before posting.

**Private backup** contains your photos, their labels and all profiles. It does not back up integration keys. Keep backup files, the SD card and any editor HTML you saved private. Screenshots can expose live readings.

Upgrade with the current installer. Earlier versions contained legacy OAuth client configuration. A new release does not remove local copies, forks or past Git commits. Revoke compromised personal credentials at their provider. See [GitHub's guidance on sensitive data](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository).

## Hardware Safety

The e-paper display should not be refreshed aggressively. Keep the normal one-minute render cadence unless you are intentionally testing hardware behavior. For partial-refresh driver changes, document the rectangle size, coordinates, controller split behavior, and any ghosting or recovery steps.
