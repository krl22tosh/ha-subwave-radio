# SUB/WAVE Radio Home Assistant integration

This repository contains the standalone Home Assistant custom integration for `subwave_radio`.

## Installation

Install through HACS as a custom repository (Integration), or copy `custom_components/subwave_radio` into your Home Assistant `config/custom_components/` directory. Restart Home Assistant and add the integration from **Settings → Devices & services**.

## Development

The integration source is in `custom_components/subwave_radio/`. See the integration manifest for its domain, version, and dependencies.


## Controls (skip / show / DJ)

Version 1.1.0 adds operator controls. These station endpoints are
admin-gated (`POST /api/dj/skip`, `POST|DELETE /api/schedule/override`,
`POST /api/settings`), separate from the private-player station password.
Set the station **admin username/password** (`ADMIN_USER`/`ADMIN_PASS` on
the controller) in the integration options (Settings → Devices & services
→ SUB/WAVE Radio → Configure) to enable:

- **Skip Current Track** button + `subwave_radio.skip_track` service
  (targeted at the track last seen on air).
- **Show** select + `subwave_radio.select_show` /
  `clear_show_override` services — pin a show until the schedule changes
  (or fixed 15–720 minutes); "Scheduled programming" clears the pin.
- **DJ** select + `subwave_radio.select_dj` service — sets the
  operator-selected persona; a live show's own persona still wins on air.

Show/DJ options populate from the station's public `/api/schedule` and
`/api/personas` rosters. Without admin credentials the controls raise a
clear error and everything else keeps working.
