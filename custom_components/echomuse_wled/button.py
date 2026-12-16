"""Stop button for EchoMuse WLED Effects (alongside select's 'off' option,
for a one-tap dashboard stop that doesn't require opening the dropdown)."""
from __future__ import annotations

import logging

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import EchoMuseWledError
from .const import CONF_DEVICE_ID, DOMAIN, EFFECT_OFF
from .runtime import EchoMuseWledRuntime

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    runtime: EchoMuseWledRuntime = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([EchoMuseWledStopButton(entry, runtime)])


class EchoMuseWledStopButton(CoordinatorEntity, ButtonEntity):
    _attr_has_entity_name = True
    _attr_name = "WLED Stop"
    _attr_icon = "mdi:led-off"

    def __init__(self, entry: ConfigEntry, runtime: EchoMuseWledRuntime) -> None:
        super().__init__(runtime.coordinator)
        self._runtime = runtime
        self._attr_unique_id = f"{entry.entry_id}_stop"
        device_id = entry.data[CONF_DEVICE_ID]
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, device_id)})

    @property
    def available(self) -> bool:
        return self._runtime.available

    async def async_press(self) -> None:
        try:
            await self._runtime.client.stop_effect()
        except EchoMuseWledError as err:
            raise HomeAssistantError(f"Could not stop the WLED effect: {err}") from err
        self._runtime.current_effect = EFFECT_OFF
