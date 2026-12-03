# CHANGELOG

<!-- version list -->

## v1.1.0 (2026-12-03)

### Bug Fixes

- Accept newer pyseventeentrack versions and ship brand icons
  ([`e01f4ea`](https://github.com/RomRider/ha-seventeentrack/commit/e01f4eae4552ec7750553bbca5df06f63b050f65))

- Restore the productivity_information integration category
  ([`4ca9249`](https://github.com/RomRider/ha-seventeentrack/commit/4ca92499544e29080f18be98660f52643db421e9))

### Chores

- Add the Apache-2.0 license inherited from Home Assistant core
  ([`a40e7f6`](https://github.com/RomRider/ha-seventeentrack/commit/a40e7f64dd6fa9b2d7186065ece52b3f865cae5a))

### Continuous Integration

- Drop the pytest-timeout plugin from the test run
  ([`7849029`](https://github.com/RomRider/ha-seventeentrack/commit/7849029d467a951aa45dfe8a674dc2b0eb53006d))

### Features

- Use the tracking number for package sensor entity IDs
  ([`3cbd451`](https://github.com/RomRider/ha-seventeentrack/commit/3cbd45196442a3a2dd42fed8615313ff47d68a53))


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
