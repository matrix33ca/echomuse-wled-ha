"""Speed/intensity sliders for EchoMuse WLED Effects.

Changing either, while an effect is active, re-issues start_effect with the
new value against the currently selected effect (same semantics as WLED's
own sx/ix sliders -- live-adjust a running effect rather than requiring a
restart).
"""
from __future__ import annotations

import logging

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import EchoMuseWledError
from .const import CONF_DEVICE_ID, DOMAIN, EFFECT_OFF
from .runtime import EchoMuseWledRuntime

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    runtime: EchoMuseWledRuntime = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            _EchoMuseWledParam(entry, runtime, "speed", "WLED Speed", "mdi:speedometer"),
            _EchoMuseWledParam(
                entry, runtime, "intensity", "WLED Intensity", "mdi:brightness-6"
            ),
        ]
    )


class _EchoMuseWledParam(NumberEntity):
    _attr_has_entity_name = True
    _attr_native_min_value = 0
    _attr_native_max_value = 255
    _attr_native_step = 1
    _attr_mode = NumberMode.SLIDER

    def __init__(
        self,
        entry: ConfigEntry,
        runtime: EchoMuseWledRuntime,
        field: str,
        name: str,
        icon: str,
    ) -> None:
        self._runtime = runtime
        self._field = field
        self._attr_name = name
        self._attr_icon = icon
        self._attr_unique_id = f"{entry.entry_id}_{field}"
        device_id = entry.data[CONF_DEVICE_ID]
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, device_id)})

    @property
    def native_value(self) -> int:
        return getattr(self._runtime, self._field)

    async def async_set_native_value(self, value: float) -> None:
        setattr(self._runtime, self._field, int(value))
        self.async_write_ha_state()

        if self._runtime.current_effect == EFFECT_OFF:
            return  # nothing running yet -- just remember the value
        try:
            await self._runtime.client.start_effect(
                self._runtime.current_effect,
                speed=self._runtime.speed,
                intensity=self._runtime.intensity,
            )
        except EchoMuseWledError as err:
            _LOGGER.error(
                "Failed to re-apply %s=%s to running effect %r: %s",
                self._field,
                value,
                self._runtime.current_effect,
                err,
            )
