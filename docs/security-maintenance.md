# Security checks for maintainers

[Device credential map and private reporting](../SECURITY.md) · [Installation and recovery](../onboard/README.md)

## Start a fork

GitHub repository switches do not travel with Git commits. Use a test pull request to establish check names before requiring them. Run `python -B tools/check_repository.py OWNER/REPO` with the GitHub CLI signed in as a repository administrator. This read-only check reports missing protections and unavailable checks without retrieving secret values. Inspect the following settings in the UI as well.

- Under **Settings → Advanced Security**, enable private vulnerability reporting, secret scanning, push protection, the dependency graph, Dependabot alerts, malware alerts, security updates and grouped updates. Enable version updates explicitly on a fork. The [schedule](../.github/dependabot.yml) covers Python and GitHub Actions. OS packages installed on a Pi must be patched separately.
- Enable CodeQL default setup on Python, JavaScript and Actions. Review existing results and check new pull requests. Check the [security overview](https://docs.github.com/en/code-security) after changing available languages or subscription.
- Under **Actions → General**, use a read-only default token, prevent workflow PR approval, require approval from all outside contributors and restrict workflows to pinned GitHub-owned actions. Review workflow changes before approving a fork run. Never use a production credential to test a pull request.
- Under **Rules → Rulesets**, protect the default branch from deletion and force pushes. Require a pull request, resolved review threads and passing up-to-date `test` and `security` checks from GitHub Actions. A solo maintainer can merge their own passing pull request. Require an independent approval when another maintainer is available. Protect `paperboard-v*` tags from updates and deletion.
- Decide on immutable releases before publishing. [GitHub's release protections](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases) prevent replacing or removing individual assets once published. Prepare every asset in a draft first.

## Add a provider

1. Keep public labels and field roles in the catalog. Use fictional data for tests and examples. Never export the device's own configuration as a fixture.
2. Request only required permissions. Validate the destination before applying credentials and on every connection. For OAuth, bind the provider, browser, state and redirect URI. Check provider support for PKCE. Block unexpected redirects. Discard failed response bodies.
3. Store refreshable credentials under the device keys directory. Use opaque IDs and [private atomic writes](../dashboard/private_store.py). Document retention, renewal, disconnection and provider revocation. Never copy keys into a template, backup, URL, debug bundle or log.
4. Exercise empty, saved, replaced, revoked and expired states with fake data. Verify that a blank input preserves the existing secret, explicit removal works and changing a destination cannot transfer a credential to another host. Test status, defaults, failures, debug output, backups and exports.
5. Keep configuration and integration changes independent of display timing. Test the upgrade and rollback paths on synthetic data.

## Before pushing and releasing

Install Gitleaks locally and run `gitleaks git --staged --redact=100` before committing. If it finds an actual key, stop, revoke it and remove the material before pushing. CI scans the current source and incoming commit range, including intermediate commits. Its redaction protects logs. It cannot undo a push. Changes to the scanner version must include the matching upstream digest.

Use a clean checkout of the reviewed commit. Work outside the checkout for output. Run [the checks](../.github/workflows/checks.yml) first. For the Windows installer, supply the original CPython embeddable archive matching the digest in [package.py](../onboard/package.py).

```sh
mkdir -p ../release
python -B onboard/package.py ../release/Paperboard.zip
python -B onboard/package.py ../release/Paperboard-Windows-x64.zip --embed ../python-embed.zip
python -B tools/check_package.py --embed ../python-embed.zip ../release/Paperboard.zip ../release/Paperboard-Windows-x64.zip
gitleaks dir ../release --max-archive-depth=5 --redact=100
```

The checker compares launcher files, embedded runtime, device contents and source revision. Review filenames and visual examples for personal data that a token detector cannot recognize. Attach both packages and their SHA-256 sums to a draft tied to the reviewed commit. After publishing, download both ZIPs and compare their hashes with the verified originals. For immutable releases also run [GitHub's release and asset verification](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/secure-your-dependencies/verify-release-integrity).
