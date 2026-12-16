# EchoMuse WLED Effects (Home Assistant integration) -- retired, see below

> **Status: not recommended for the EchoMuse Home Assistant add-on.**
> If your EchoMuse controller runs as the official Home Assistant add-on
> (`ECHOMUSE_HOME_ASSISTANT_INGRESS=true`), this integration cannot work:
> the add-on's admin REST API is only reachable through Home Assistant's
> own ingress session, and local/standalone admin auth is deliberately
> unreachable under that mode (see `em_ingressauth.py` in the controller
> source -- this is a security control, not a bug). A bare `host:port` +
> admin-token client like this one will get `401`/`403` on every call.
>
> **Use the native ESPHome Button entities instead.** Once the WLED
> effects engine (`em_wled_effects.py`) is present on your controller, it
> exposes its effects as plain ESPHome Button entities on the same device
> your Echo already shows up as in Home Assistant -- no custom component,
> no token, no HACS install, and no ingress problem, because they ride the
> same native ESPHome protocol your media-player controls already use.
> They just appear under that device's entities once the firmware/
> controller side is updated and it reconnects. A working example (6
> buttons -- Next, Stop, Confetti, Scan Dual, Chase Flash, Rainbow) is
> already shipped as part of
> [the upstream PR](https://github.com/wilbowes/EchoMuse/pulls).

This repo is kept around for reference (and for anyone running EchoMuse
**standalone**, outside the Home Assistant add-on wrapper, where the admin
API's normal password auth is still reachable) rather than deleted outright.
If that's your situation, the original design below still applies.

---

## Original design (standalone EchoMuse only)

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

### Requirements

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

**This token/login path does not exist under the Home Assistant add-on
deployment** -- see the warning at the top of this file.

### Install (HACS)

1. HACS -> Integrations -> ... -> Custom repositories -> add this repo's
   URL, category "Integration".
2. Install "EchoMuse WLED Effects", restart Home Assistant.
3. Settings -> Devices & Services -> Add Integration -> "EchoMuse WLED
   Effects". Enter your controller's host/port (default port `8768`), the
   `device_id` of the Echo you want to control, and your admin token.

### Known limitations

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
- **Does not work under the Home Assistant add-on deployment at all** --
  see the warning at the top of this file.

## License

MIT -- see `LICENSE`. This integration talks to EchoMuse over HTTP; it does
not bundle or modify EchoMuse's own (also MIT) code.
