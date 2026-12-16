"""EchoMuse WLED Effects -- drive the custom WLED-style ring effects engine
(em_wled_effects.py) on a rooted-Echo EchoMuse controller from native HA
entities, via the controller's admin REST route.

Standalone EchoMuse installs only -- see README for why this can't reach
the controller under the official Home Assistant add-on."""
from __future__ import annotations

import logging
from datetime import timedelta

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .api import (
    EchoMuseWledAuthError,
    EchoMuseWledClient,
    EchoMuseWledConnectionError,
    EchoMuseWledForbiddenError,
)
from .const import CONF_DEVICE_ID, CONF_PASSWORD, CONF_USERNAME, DOMAIN, SCAN_INTERVAL_SECONDS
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
        username=entry.data[CONF_USERNAME],
        password=entry.data[CONF_PASSWORD],
    )

    try:
        await client.ensure_admin()
    except EchoMuseWledConnectionError as err:
        await session.close()
        raise ConfigEntryNotReady(str(err)) from err
    except (EchoMuseWledAuthError, EchoMuseWledForbiddenError) as err:
        await session.close()
        raise ConfigEntryAuthFailed(str(err)) from err

    async def _poll() -> bool:
        """Return whether the device is currently connected. Never raises --
        a poll failure just means 'not available right now', not a reason
        to take the whole config entry down."""
        try:
            return await client.is_connected()
        except Exception:  # noqa: BLE001
            _LOGGER.debug("EchoMuse WLED poll failed", exc_info=True)
            return False

    coordinator: DataUpdateCoordinator[bool] = DataUpdateCoordinator(
        hass,
        _LOGGER,
        name=f"{DOMAIN}_{entry.data[CONF_DEVICE_ID]}",
        update_method=_poll,
        update_interval=timedelta(seconds=SCAN_INTERVAL_SECONDS),
    )
    await coordinator.async_config_entry_first_refresh()

    runtime = EchoMuseWledRuntime(client=client, coordinator=coordinator)
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = runtime

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        runtime: EchoMuseWledRuntime = hass.data[DOMAIN].pop(entry.entry_id)
        await runtime.client.session.close()
    return unload_ok
