"""Shared per-config-entry state: the API client plus the last-commanded
effect/speed/intensity, so the number sliders can re-trigger the currently
selected effect with new parameters without duplicating that bookkeeping
in each platform file."""
from __future__ import annotations

from dataclasses import dataclass

from .api import EchoMuseWledClient
from .const import DEFAULT_INTENSITY, DEFAULT_SPEED, EFFECT_OFF


@dataclass
class EchoMuseWledRuntime:
    client: EchoMuseWledClient
    current_effect: str = EFFECT_OFF
    speed: int = DEFAULT_SPEED
    intensity: int = DEFAULT_INTENSITY
