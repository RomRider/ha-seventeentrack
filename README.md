# ha-seventeentrack

Fork of the Home Assistant core `seventeentrack` (17TRACK) integration, packaged as a
custom component. Forked from `home-assistant/core` tag **2026.12.0**
(`homeassistant/components/seventeentrack`, commit 7574142).

Because it keeps the `seventeentrack` domain, it overrides the built-in integration
and existing config entries keep working.

## Install

Copy (or symlink) `custom_components/seventeentrack` into your Home Assistant
`config/custom_components/` directory and restart.

Requires Home Assistant >= 2026.12.0 (the code uses `probatio` and
`CommonServiceArgument`, which older releases don't have).

## Differences from upstream

Fixes:

- **Package details are back.** Upstream removed the per-package sensors in 2025.
  The fork creates `sensor.17track_package_<name>` again for each package (state is
  the status, with location, info text, timestamp, countries and tracking number as
  attributes). It also adds back the `packages` attribute on the summary sensors.
  Package sensors are added and removed as packages come and go. Delivered packages
  are removed when "show delivered" is off, and a persistent notification is raised
  once when a package becomes delivered.
- **Data no longer stops updating after a while.** The 17track login session expires
  and upstream never logged in again, so every refresh failed until HA restarted.
  The coordinator (and the services) now log in again and retry once when the API
  reports the session is gone.
- **Reload / options changes work.** Upstream has no `async_unload_entry`, so the
  entry can't be unloaded or reloaded. The options flow now reloads the entry so
  "show archived/delivered" changes apply immediately.

Packaging:

- `strings.json` references resolved into `translations/en.json` (custom components
  can't use `[%key:...%]` references).
- `version` added to `manifest.json`.

## Tests

```sh
python -m venv .venv
.venv/bin/pip install pytest-homeassistant==2026.12.0 pyseventeentrack==1.2.0
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest \
  -p pytest_homeassistant.bootstrap -p pytest_asyncio.plugin -p pytest_freezer \
  -p syrupy -p pytest_socket -p pytest_aiohttp.plugin -p pytest_timeout
```

(Plugin autoload is disabled because one of the auto-loaded plugins imports `httpx`
before Home Assistant can alias it.)
