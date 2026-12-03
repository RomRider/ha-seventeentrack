# 17TRACK for Home Assistant (fork)

Track your 17TRACK parcels in Home Assistant, with a sensor for each package.

This is a fork of the built-in 17TRACK integration that fixes what the official
version broke:

- **Package details are back.** Each parcel gets its own sensor showing its status,
  where it is, and the latest tracking update. The official integration removed these
  in 2025.
- **It keeps working.** The official integration stops updating once your 17TRACK
  login expires, until you restart Home Assistant. This version logs in again
  automatically.
- **Options apply straight away.** Changing "show archived" or "show delivered" no
  longer needs a restart.

## Installation

### With HACS (recommended)

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=RomRider&repository=ha-seventeentrack&category=integration)

1. Click the button above. If it doesn't work, open **HACS** in Home Assistant, go to
   the **⋮** menu → **Custom repositories**, add
   `https://github.com/RomRider/ha-seventeentrack` with the type **Integration**.
2. Click **Download**.
3. Restart Home Assistant.

### Manually

1. Download this repository.
2. Copy the `custom_components/seventeentrack` folder into the `custom_components`
   folder of your Home Assistant configuration (create it if it doesn't exist).
3. Restart Home Assistant.

Requires Home Assistant **2026.12** or newer.

## Setup

[![Open your Home Assistant instance and start setting up 17TRACK.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=seventeentrack)

Go to **Settings → Devices & services → Add integration**, search for **17TRACK**, and
sign in with your 17TRACK account.

**Already using the built-in 17TRACK integration?** Nothing to do: this version takes
its place and keeps your existing setup. Home Assistant will show a warning in the log
that a custom integration is replacing a built-in one; that's expected.

## What you get

**One sensor per package.** Its entity ID uses the tracking number, which is unique,
for example `sensor.17track_package_lx123456789fr`. Its display name uses the
package's name in 17TRACK (or the tracking number if it has none), for example
"17Track Package New headphones".

- State: the package status (In Transit, Ready to be Picked Up, Delivered, …)
- Attributes: location, latest tracking info, last update time, origin and destination
  country, package type, tracking number

**One sensor per status** (In transit, Delivered, Alert, …) with the number of packages
in that status, plus a `packages` attribute listing them.

**A notification when a package is delivered.** Delivered packages disappear from your
sensors unless you turn on "show delivered".

### Options

Under **Settings → Devices & services → 17TRACK → Configure**:

| Option | What it does |
| --- | --- |
| Show archived | Also create sensors for packages you've archived in 17TRACK |
| Show delivered | Keep sensors for delivered packages instead of removing them |

### Actions

The integration's actions still work as before, for use in automations and scripts:

- `seventeentrack.get_packages`: list your packages, optionally filtered by status
- `seventeentrack.add_package`: add a tracking number to your 17TRACK account
- `seventeentrack.archive_package`: archive a package

## Problems?

[Open an issue](https://github.com/RomRider/ha-seventeentrack/issues). It helps to
include debug logs; turn them on with:

```yaml
logger:
  logs:
    custom_components.seventeentrack: debug
```

Debug logs contain responses from 17TRACK, including your login. Look them over before
sharing.

---

## Development

Forked from `home-assistant/core` tag 2026.12.0 (commit 7574142). Changes from
upstream:

- Per-package sensors and the summary sensors' `packages` attribute restored.
- The coordinator and actions log in again and retry once when 17TRACK reports the
  session has expired.
- `async_unload_entry` added, and the options flow reloads the entry.
- `strings.json` references resolved into `translations/en.json`, `version` added to
  `manifest.json`.

Run the tests:

```sh
python -m venv .venv
.venv/bin/pip install pytest-homeassistant==2026.12.0 pyseventeentrack==1.2.0
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest \
  -p pytest_homeassistant.bootstrap -p pytest_asyncio.plugin -p pytest_freezer \
  -p syrupy -p pytest_socket -p pytest_aiohttp.plugin
```

Plugin autoload is turned off because one of the auto-loaded plugins imports `httpx`
before Home Assistant can alias it.

### Releasing

Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/):
`fix: …` for bug fixes, `feat: …` for new features, `feat!: …` (or a
`BREAKING CHANGE:` footer) for breaking changes. Other types (`docs:`, `ci:`,
`chore:`, `test:`, `refactor:`) don't trigger a release.

To release, run the **Release** workflow from the Actions tab on `main`. It runs the
tests, then [python-semantic-release](https://python-semantic-release.readthedocs.io/)
picks the next version from the commits since the last tag, writes it into
`manifest.json`, adds the entry to `CHANGELOG.md`, tags, and publishes a GitHub
release with `seventeentrack.zip` attached, which is what HACS installs. Choose
`patch`/`minor`/`major` instead of `auto` to force the bump.

Preview the next version locally with
`uvx --from python-semantic-release==10.7.0 semantic-release --noop version --print`.
