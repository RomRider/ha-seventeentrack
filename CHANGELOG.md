# CHANGELOG

<!-- version list -->

## v1.0.0 (2026-12-03)

First release of the fork, based on the Home Assistant 2026.12.0 built-in 17TRACK
integration.

### Bug Fixes

- Restore a sensor per package, with its status, location, latest tracking info and
  countries, and the `packages` attribute on the status summary sensors.
- Log in to 17TRACK again when the session expires, instead of failing every update
  until Home Assistant restarts.
- Support unloading and reloading the integration, and apply option changes
  immediately.
- Send a single notification when a package becomes delivered.
