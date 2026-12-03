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

- `strings.json` references resolved into `translations/en.json` (custom components
  can't use `[%key:...%]` references).
- `version` added to `manifest.json`.

## Tests

`tests/` holds the upstream tests; they run from a home-assistant/core checkout
(`pytest-homeassistant-custom-component` would need import paths adjusted).
