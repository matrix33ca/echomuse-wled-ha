"""EchoMuse WLED Effects -- drive the custom WLED-style ring effects engine
(em_wled_effects.py) on a rooted-Echo EchoMuse controller from native HA
entities, via the controller's admin REST route."""
from __future__ import annotations

import logging

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .api import EchoMuseWledClient
from .const import CONF_ADMIN_TOKEN, CONF_DEVICE_ID, DOMAIN
from .runtime import EchoMuseWledRuntime

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.SELECT, Platform.NUMBER, Platform.BUTTON]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    session = aiohttp.ClientSession()
    client = EchoMuseWledClient(
        session=session,
        host=entry.data["host"],
        port=entry.data["port"],
        device_id=entry.data[CONF_DEVICE_ID],
        admin_token=entry.data[CONF_ADMIN_TOKEN],
    )
    runtime = EchoMuseWledRuntime(client=client)

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = runtime

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        runtime: EchoMuseWledRuntime = hass.data[DOMAIN].pop(entry.entry_id)
        await runtime.client.session.close()
    return unload_ok
