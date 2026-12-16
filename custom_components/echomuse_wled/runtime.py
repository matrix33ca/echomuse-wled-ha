"""Shared per-config-entry state: the API client, a coordinator polling the
device's connected/offline status, and the last-commanded effect/speed/
intensity, so the number sliders can re-trigger the currently selected
effect with new parameters without duplicating that bookkeeping in each
platform file."""
from __future__ import annotations

from dataclasses import dataclass

from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .api import EchoMuseWledClient
from .const import DEFAULT_INTENSITY, DEFAULT_SPEED, EFFECT_OFF


@dataclass
class EchoMuseWledRuntime:
    client: EchoMuseWledClient
    coordinator: DataUpdateCoordinator
    current_effect: str = EFFECT_OFF
    speed: int = DEFAULT_SPEED
    intensity: int = DEFAULT_INTENSITY

    @property
    def available(self) -> bool:
        """True once the device has been seen connected at least once."""
        return bool(self.coordinator.data)
