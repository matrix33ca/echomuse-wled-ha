"""Thin async client for the EchoMuse controller's admin WLED-effect route.

Talks to:
    POST   http://<host>:<port>/api/devices/{device_id}/wled_effect
    DELETE http://<host>:<port>/api/devices/{device_id}/wled_effect

There is currently no read-only/status endpoint on the controller for this
feature, so this client is fire-and-forget: it reports success/failure of
the HTTP call itself, not the live state of the ring. Entities built on top
of it track their own last-commanded state (see select.py/number.py).
"""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass

import aiohttp

_LOGGER = logging.getLogger(__name__)

TIMEOUT = aiohttp.ClientTimeout(total=10)


class EchoMuseWledError(Exception):
    """Raised when the controller rejects or can't be reached for a WLED command."""


@dataclass
class EchoMuseWledClient:
    session: aiohttp.ClientSession
    host: str
    port: int
    device_id: str
    admin_token: str

    @property
    def _url(self) -> str:
        return f"http://{self.host}:{self.port}/api/devices/{self.device_id}/wled_effect"

    @property
    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.admin_token}"}

    async def start_effect(
        self,
        effect: str,
        speed: int = 160,
        intensity: int = 140,
        colors: list[tuple[int, int, int]] | None = None,
    ) -> bool:
        body = {"effect": effect, "speed": speed, "intensity": intensity}
        if colors:
            body["colors"] = [list(c) for c in colors]
        try:
            async with self.session.post(
                self._url, json=body, headers=self._headers, timeout=TIMEOUT
            ) as resp:
                if resp.status == 401 or resp.status == 403:
                    raise EchoMuseWledError(
                        "Controller rejected the admin token (401/403). "
                        "Re-mint one from the controller's own dashboard."
                    )
                if resp.status == 409:
                    raise EchoMuseWledError(
                        f"Device {self.device_id} is not connected to the controller."
                    )
                if resp.status == 400:
                    data = await resp.json()
                    raise EchoMuseWledError(data.get("message", "Unknown effect name."))
                resp.raise_for_status()
                data = await resp.json()
                return bool(data.get("started"))
        except asyncio.TimeoutError as err:
            raise EchoMuseWledError(f"Timed out reaching {self.host}:{self.port}") from err
        except aiohttp.ClientConnectorError as err:
            raise EchoMuseWledError(f"Could not reach controller at {self.host}:{self.port}") from err

    async def stop_effect(self) -> bool:
        try:
            async with self.session.delete(
                self._url, headers=self._headers, timeout=TIMEOUT
            ) as resp:
                if resp.status == 401 or resp.status == 403:
                    raise EchoMuseWledError(
                        "Controller rejected the admin token (401/403)."
                    )
                resp.raise_for_status()
                data = await resp.json()
                return bool(data.get("stopped"))
        except asyncio.TimeoutError as err:
            raise EchoMuseWledError(f"Timed out reaching {self.host}:{self.port}") from err
        except aiohttp.ClientConnectorError as err:
            raise EchoMuseWledError(f"Could not reach controller at {self.host}:{self.port}") from err
