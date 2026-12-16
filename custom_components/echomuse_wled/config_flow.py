"""Config flow for EchoMuse WLED Effects.

No read-only endpoint exists on the controller yet to validate the host/
token pair without side effects (every known route either starts or stops
an effect), so this flow does a plain TCP reachability check on submit and
otherwise trusts the input -- the entities themselves will surface an
auth/connection error the first time a command actually fails.
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResult

from .const import CONF_ADMIN_TOKEN, CONF_DEVICE_ID, DEFAULT_PORT, DOMAIN

_LOGGER = logging.getLogger(__name__)

STEP_USER_SCHEMA = vol.Schema(
    {
        vol.Required("host"): str,
        vol.Required("port", default=DEFAULT_PORT): int,
        vol.Required(CONF_DEVICE_ID): str,
        vol.Required(CONF_ADMIN_TOKEN): str,
    }
)


async def _can_reach(hass: HomeAssistant, host: str, port: int) -> bool:
    try:
        fut = asyncio.open_connection(host, port)
        reader, writer = await asyncio.wait_for(fut, timeout=5)
        writer.close()
        return True
    except (OSError, asyncio.TimeoutError):
        return False


class EchoMuseWledConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for EchoMuse WLED Effects."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            unique_id = f"{user_input['host']}:{user_input[CONF_DEVICE_ID]}"
            await self.async_set_unique_id(unique_id)
            self._abort_if_unique_id_configured()

            if not await _can_reach(self.hass, user_input["host"], user_input["port"]):
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(
                    title=f"EchoMuse WLED ({user_input[CONF_DEVICE_ID]})",
                    data=user_input,
                )

        return self.async_show_form(
            step_id="user", data_schema=STEP_USER_SCHEMA, errors=errors
        )
