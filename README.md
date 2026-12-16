# EchoMuse WLED Effects (Home Assistant integration)

A HACS-installable Home Assistant custom component that gives you a real
effect picker -- not just cycle/stop buttons -- for the WLED-style LED-ring
effects engine (`em_wled_effects.py`) running on a rooted-Echo
[EchoMuse](https://github.com/wilbowes/EchoMuse) controller.

Adds, per configured device:

- `select.wled_effect` -- pick any of 18 effects by name (`confetti`,
  `rainbow_cycle`, `scan_dual`, `twinkle`, ... see
  `custom_components/echomuse_wled/const.py` for the full list), or `off`.
- `number.wled_speed` / `number.wled_intensity` -- 0-255 sliders, WLED's own
  sx/ix convention. Changing either while an effect is running live-updates
  it instead of requiring a restart.
- `button.wled_stop` -- one-tap stop, for a dashboard that doesn't want to
  open the effect dropdown just to turn the ring off.

## Requirements

This integration is a **client only** -- it does not include or install the
effects engine itself. Your EchoMuse controller needs the WLED effects
engine already present, either from
[the upstream PR](https://github.com/wilbowes/EchoMuse/pulls) once merged,
or a controller image built with it included. It also needs an admin
bearer token, minted from the controller's own dashboard, with access to:

```
POST   /api/devices/{device_id}/wled_effect
DELETE /api/devices/{device_id}/wled_effect
```

## Install (HACS)

1. HACS -> Integrations -> ... -> Custom repositories -> add this repo's
   URL, category "Integration".
2. Install "EchoMuse WLED Effects", restart Home Assistant.
3. Settings -> Devices & Services -> Add Integration -> "EchoMuse WLED
   Effects". Enter your controller's host/port (default port `8768`), the
   `device_id` of the Echo you want to control, and your admin token.

## Known limitations

- **No status polling.** The controller has no read-only endpoint for this
  feature yet, so `select.wled_effect` tracks the last effect *you*
  commanded through Home Assistant, not the ring's live state -- if
  something else (a physical button, another automation) changes it, this
  entity won't know until you command it again.
- **Config-flow validation is a bare TCP check**, not an authenticated one,
  for the same reason -- there's no safe (non-side-effecting) endpoint to
  validate against yet. A bad admin token won't surface until you actually
  pick an effect.
- One config entry per device. Multiple rooted Echoes need one entry each.

## License

MIT -- see `LICENSE`. This integration talks to EchoMuse over HTTP; it does
not bundle or modify EchoMuse's own (also MIT) code.
