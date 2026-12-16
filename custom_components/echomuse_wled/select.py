"""Effect picker for EchoMuse WLED Effects.

Local/optimistic state for the effect itself: there's no status endpoint on
the controller to poll for the ring's live state, so this entity remembers
the last effect it successfully commanded. Availability, however, IS real:
it tracks the coordinator's connected/offline poll.
"""
from __future__ import annotations

import logging

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import EchoMuseWledError
from .const import CONF_DEVICE_ID, DOMAIN, EFFECT_NAMES, EFFECT_OFF
from .runtime import EchoMuseWledRuntime

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    runtime: EchoMuseWledRuntime = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([EchoMuseWledEffectSelect(entry, runtime)])


class EchoMuseWledEffectSelect(CoordinatorEntity, SelectEntity):
    _attr_has_entity_name = True
    _attr_name = "WLED Effect"
    _attr_assumed_state = True
    _attr_icon = "mdi:led-strip-variant"

    def __init__(self, entry: ConfigEntry, runtime: EchoMuseWledRuntime) -> None:
        super().__init__(runtime.coordinator)
        self._runtime = runtime
        self._attr_unique_id = f"{entry.entry_id}_effect"
        self._attr_options = [EFFECT_OFF, *EFFECT_NAMES]
        self._attr_current_option = EFFECT_OFF
        device_id = entry.data[CONF_DEVICE_ID]
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device_id)},
            name=f"EchoMuse WLED ({device_id})",
            manufacturer="Jasher / EchoMuse community",
            model="WLED Ring Effects",
        )

    @property
    def available(self) -> bool:
        return self._runtime.available

    async def async_select_option(self, option: str) -> None:
        if option == EFFECT_OFF:
            try:
                await self._runtime.client.stop_effect()
            except EchoMuseWledError as err:
                raise HomeAssistantError(f"Could not stop the WLED effect: {err}") from err
            self._runtime.current_effect = EFFECT_OFF
            self._attr_current_option = EFFECT_OFF
            self.async_write_ha_state()
            return

        try:
            await self._runtime.client.start_effect(
                option,
                speed=self._runtime.speed,
                intensity=self._runtime.intensity,
            )
        except EchoMuseWledError as err:
            raise HomeAssistantError(
                f"Could not start WLED effect {option!r}: {err}") from err
        self._runtime.current_effect = option
        self._attr_current_option = option
        self.async_write_ha_state()
