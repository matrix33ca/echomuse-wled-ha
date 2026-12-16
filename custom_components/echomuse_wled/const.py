"""Constants for the EchoMuse WLED Effects integration."""

DOMAIN = "echomuse_wled"

CONF_DEVICE_ID = "device_id"
CONF_USERNAME = "username"
CONF_PASSWORD = "password"

DEFAULT_PORT = 8768

# How often to poll GET /api/devices/{id} for connected/offline status.
# This is the only state the controller reports for a device; it drives
# each entity's `available`.
SCAN_INTERVAL_SECONDS = 30

# Must match em_wled_effects.EFFECT_NAMES on the controller. Kept as a plain
# list here (not fetched at runtime) because there is no read-only endpoint
# on the controller yet to query it -- see README "Known limitations".
EFFECT_NAMES = [
    "solid",
    "blink",
    "breathe",
    "wipe",
    "colorloop",
    "scan",
    "scan_dual",
    "chase_flash",
    "theater_chase",
    "theater_chase_rainbow",
    "running_lights",
    "twinkle",
    "sparkle",
    "fire_flicker",
    "confetti",
    "rainbow_cycle",
    "bpm",
    "colorwaves",
]

EFFECT_OFF = "off"

DEFAULT_SPEED = 160
DEFAULT_INTENSITY = 140
