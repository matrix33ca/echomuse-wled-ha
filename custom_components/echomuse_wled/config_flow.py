"""Config flow for EchoMuse WLED Effects.

Validates for real, against the controller's actual auth endpoints, rather
than a bare TCP check: logs in with the given username/password, confirms
the account is an admin (required for the wled_effect route), and confirms
the given device_id actually exists -- each with its own distinct error so
a typo in any one field is obvious instead of surfacing as a silent failure
the first time an effect is commanded.
"""
from __future__ import annotations

import logging
from typing import Any

import aiohttp
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResult

from .api import (
    EchoMuseWledAuthError,
    EchoMuseWledClient,
    EchoMuseWledConnectionError,
    EchoMuseWledDeviceNotFoundError,
    EchoMuseWledForbiddenError,
)
from .const import CONF_DEVICE_ID, CONF_PASSWORD, CONF_USERNAME, DEFAULT_PORT, DOMAIN

_LOGGER = logging.getLogger(__name__)

STEP_USER_SCHEMA = vol.Schema(
    {
        vol.Required("host"): str,
        vol.Required("port", default=DEFAULT_PORT): int,
        vol.Required(CONF_DEVICE_ID): str,
        vol.Required(CONF_USERNAME): str,
        vol.Required(CONF_PASSWORD): str,
    }
)


async def _validate(hass: HomeAssistant, user_input: dict[str, Any]) -> None:
    """Raise one of the EchoMuseWled* errors on the first thing that's wrong."""
    session = aiohttp.ClientSession()
    try:
        client = EchoMuseWledClient(
            session=session,
            host=user_input["host"],
            port=user_input["port"],
            device_id=user_input[CONF_DEVICE_ID],
            username=user_input[CONF_USERNAME],
            password=user_input[CONF_PASSWORD],
        )
        await client.ensure_admin()
        await client.get_device()
    finally:
        await session.close()


class EchoMuseWledConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for EchoMuse WLED Effects."""

    VERSION = 2

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            unique_id = f"{user_input['host']}:{user_input[CONF_DEVICE_ID]}"
            await self.async_set_unique_id(unique_id)
            self._abort_if_unique_id_configured()

            try:
                await _validate(self.hass, user_input)
            except EchoMuseWledConnectionError:
                errors["base"] = "cannot_connect"
            except EchoMuseWledAuthError:
                errors["base"] = "invalid_auth"
            except EchoMuseWledForbiddenError:
                errors["base"] = "not_admin"
            except EchoMuseWledDeviceNotFoundError:
                errors[CONF_DEVICE_ID] = "device_not_found"
            except Exception:  # noqa: BLE001 -- surface as a generic error, don't crash the flow
                _LOGGER.exception("Unexpected error validating EchoMuse WLED setup")
                errors["base"] = "unknown"
            else:
                return self.async_create_entry(
                    title=f"EchoMuse WLED ({user_input[CONF_DEVICE_ID]})",
                    data=user_input,
                )

        return self.async_show_form(
            step_id="user", data_schema=STEP_USER_SCHEMA, errors=errors
        )
