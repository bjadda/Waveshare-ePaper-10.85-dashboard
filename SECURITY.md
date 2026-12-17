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

## Where secrets live

Treat the Pi account, root, the SD card and every disk image as trusted. Paperboard starts unattended. **Provider secrets are readable by that account.** They are protected with file permissions, not disk encryption. A key beside the ciphertext on the same card would offer little protection against card theft. Use a dedicated account, restrict physical access, encrypt external backups and use the narrowest provider permissions available.

| Data | Location on a managed Pi | Protection |
| --- | --- | --- |
| Editor password | `~/paperboard/keys/password.json` | Salted PBKDF2-HMAC-SHA256, 600,000 iterations and 16 random salt bytes |
| Browser access | `~/paperboard/keys/sessions.json` | SHA-256 digests and expiries. The raw token is in a Secure, HttpOnly, SameSite=Strict cookie. |
| Pairing and camera | `/run/paperboard-web/pair.json` and web process memory | Single-use display code valid for five minutes. Camera authorization lasts five minutes per session. |
| HTTPS identity | `~/paperboard/keys/device.key` and `device.pem` | Device-specific private key and self-signed certificate. Verify the fingerprint over SSH before signing in. |
| Home Assistant and GitHub sign-ins | `~/paperboard/keys/ha-*.json` and `gh-*.json` | Config holds an opaque reference. Home Assistant access tokens are cached in memory. Saved provider credentials can authorize future requests. |
| Manual tokens, Bambu code, calendar links, classic providers | `~/paperboard/current/dashboard_config.json`, `config.env`, local token and session files | Recoverable credentials. Saved secret fields stay blank in the configurator. Enter a replacement or explicitly clear a saved value. |
| Photos, sensor choices, names and schedules | `~/paperboard/current/hub.json` and local backups | Private household data. A display frame and browser drafts may contain readings or pictures. |

The managed installer restricts the keys and release directories to the owner (0700), and managed credential files to 0600. It checks ownership and unexpected links before migration. Sensitive writes use a private temporary file and atomic replacement. **Retained releases can contain old credentials.** Upgrading keeps rollback available. Check earlier standalone installations, external archives and any existing `~/eink` helper separately. Never import someone else's session files. The optional classic Roborock integration reads a local Python pickle, which must come from a trusted local install.

## Web access

Only use a private network. Never forward ports to this device. Port 80 is a redirect. The LAN editor uses HTTPS on port 443. Compare its certificate fingerprint with the one shown in the installer or via the SSH launcher. Set a unique password immediately. Until then, someone who can see the display and reach the Pi can pair and change settings.

- A pairing session lasts 15 minutes. Older passwordless sessions need a new code after this upgrade. Password sessions last up to 30 days. Password changes revoke all previous sessions.
- Signed-in editors can change the entire configuration and see the stored photos. A new Home Assistant camera selection on the LAN requires password confirmation. A trusted SSH connection grants full editor access, including password reset and camera access.
- Loopback is a trust boundary. Local users on the Pi can use the managed loopback interface. The classic `config_server.py` has no login and only accepts loopback access. Use an [SSH tunnel](docs/classic.md#configure-a-classic-installation) and stop the classic server when finished.
- Keep the display out of sight of visitors if necessary. Removing power leaves the last e-paper image visible.

## Provider access

Prefer Home Assistant with a dedicated account. Only connect a server you control. HTTPS with a valid certificate is preferred. Explicit LAN HTTP sends credentials over the network without TLS. Give GitHub read access only to the chosen repository. The optional classic direct Bambu MQTT and camera clients use printer-provided certificates without verifying the peer. Use only on an isolated trusted LAN, or use the Home Assistant integration instead.

The classic Claude and Antigravity sign-ins require an interactive terminal and the full callback URL including the returned state. Never share that URL. Configure your own client where required. The OpenAI widget can reuse a local CLI account or an administrator key. Avoid privileged keys on a shared display.

## If a device, file or token is exposed

1. Disconnect the affected device. Revoke affected tokens, provider grants and printer access codes at the provider. Changing the editor password alone cannot revoke them.
2. Change the editor password from a trusted device. If the card or HTTPS key was copied, rebuild the device, create a fresh HTTPS identity and verify its fingerprint. Check retained releases, backups, logs, earlier downloads and browser storage.
3. For public exposure use [private reporting](https://github.com/bjadda/Waveshare-ePaper-10.85-dashboard/security/advisories/new). Report the affected version and filename. Omit the actual value. Revocation comes before any coordinated cleanup of Git history.

See the [maintainer checklist](docs/security-maintenance.md) for release verification, repository settings and checks for new integrations.

## Sharing and upgrade checks

The optional [Home Assistant still picker](docs/camera.md) uses the permissions of the connected account. Any editor authorized for camera access can request a still from a camera that account can access. Grant only the permissions you intend to share. Capturing a still requires explicit selection and a separate request. The daily album is opt-in for each picture.

The [news reader](docs/news.md) only polls feeds you save. Use public HTTPS subscriptions. Keep private subscription links, credentials and personal data out of feed URLs. Publishers see requests from your network.

Choose **Share template** to export one profile with generic labels, public field roles, built-in pictures and default timing. Camera images, account settings, photos, saved names, custom sensor IDs and overnight schedules stay out of this file. The layout can still indicate the kinds of devices you own. Review it before posting.

**Private backup** contains your photos, their labels and all profiles. It does not back up integration keys. Keep backup files, the SD card and any editor HTML you saved private. Screenshots can expose live readings.

Upgrade with the current installer. Earlier versions contained legacy OAuth client configuration. A new release does not remove local copies, forks or past Git commits. Revoke compromised personal credentials at their provider. See [GitHub's guidance on sensitive data](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository).

## Hardware Safety

The e-paper display should not be refreshed aggressively. Keep the normal one-minute render cadence unless you are intentionally testing hardware behavior. For partial-refresh driver changes, document the rectangle size, coordinates, controller split behavior, and any ghosting or recovery steps.
