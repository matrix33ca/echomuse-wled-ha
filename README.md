# EchoMuse WLED Effects (Home Assistant integration)

A HACS-installable Home Assistant custom component that gives you a real
effect picker -- not just cycle/stop buttons -- for the WLED-style LED-ring
effects engine (`em_wled_effects.py`) running on a rooted-Echo
[EchoMuse](https://github.com/wilbowes/EchoMuse) controller.

> **Standalone EchoMuse installs only.** If your controller runs as the
> official Home Assistant add-on
> (`ECHOMUSE_HOME_ASSISTANT_INGRESS=true`), this integration cannot reach
> it: that mode's admin login (`POST /api/auth/login`) is deliberately
> unreachable outside Home Assistant's own ingress session (see
> `em_ingressauth.py` in the controller source -- a security control, not
> a bug). Under the add-on, use the native ESPHome Button entities instead
> (Next/Stop/per-effect buttons, shipped in
> [the upstream PR](https://github.com/wilbowes/EchoMuse/pulls)) -- they
> ride the ESPHome protocol and never touch this blocked route.

Adds, per configured device:

- `select.wled_effect` -- pick any of 18 effects by name (`confetti`,
  `rainbow_cycle`, `scan_dual`, `twinkle`, ... see
  `custom_components/echomuse_wled/const.py` for the full list), or `off`.
- `number.wled_speed` / `number.wled_intensity` -- 0-255 sliders, WLED's own
  sx/ix convention. Changing either while an effect is running live-updates
  it instead of requiring a restart.
- `button.wled_stop` -- one-tap stop, for a dashboard that doesn't want to
  open the effect dropdown just to turn the ring off.

All three track **real connectivity**: a background poll of
`GET /api/devices/{device_id}` every 30 seconds drives each entity's
`available`, so they show as unavailable rather than silently failing
when the Echo itself is offline.

## Requirements

This integration is a **client only** -- it does not include or install the
effects engine itself. Your EchoMuse controller needs the WLED effects
engine already present, either from
[the upstream PR](https://github.com/wilbowes/EchoMuse/pulls) once merged,
or a controller build with it included.

It authenticates with a real EchoMuse **admin username and password** --
the same credentials you'd use to sign in to the controller's own
dashboard -- not a separately-minted token. EchoMuse sessions expire
(30 days by default), so a pasted token would eventually stop working;
logging in with credentials lets this integration re-authenticate on its
own the moment a session lapses, with nothing for you to redo.

## Install (HACS)

1. HACS -> Integrations -> ... -> Custom repositories -> add this repo's
   URL, category "Integration".
2. Install "EchoMuse WLED Effects", restart Home Assistant.
3. Settings -> Devices & Services -> Add Integration -> "EchoMuse WLED
   Effects". Enter your controller's host/port (default port `8768`), the
   `device_id` of the Echo you want to control, and an admin username and
   password.

Setup validates all of this for real before it lets you finish: it logs in,
confirms the account is an admin (readonly accounts can't reach the
wled_effect route), and confirms the device_id actually exists -- a wrong
value in any one field gets its own specific error instead of a vague
"couldn't connect".

## Known limitations

- **No effect-state polling.** The controller has no read-only endpoint for
  the ring's *current effect*, so `select.wled_effect` tracks the last
  effect *you* commanded through Home Assistant, not the ring's live state
  -- if something else (a physical button, another automation) changes it,
  this entity won't know until you command it again. Connectivity
  (online/offline) *is* polled and reflected accurately, just not which
  effect is showing.
- One config entry per device. Multiple rooted Echoes need one entry each.
- Does not work under the Home Assistant add-on deployment -- see the
  warning above.

## License

MIT -- see `LICENSE`. This integration talks to EchoMuse over HTTP; it does
not bundle or modify EchoMuse's own (also MIT) code.
