"""Async client for a standalone EchoMuse controller's real auth + admin
WLED-effect route.

Talks to:
    POST   /api/auth/login                       -- {username, password} -> {token, role}
    GET    /api/auth/me                           -- confirm the session + role
    GET    /api/devices/{device_id}               -- confirm the device exists + its
                                                       live "connected" status
    POST   /api/devices/{device_id}/wled_effect   -- start an effect
    DELETE /api/devices/{device_id}/wled_effect   -- stop it

EchoMuse sessions expire (session_expiry_days, 30 days by default), so a
token minted once and pasted in config_flow would quietly stop working a
month later. This client logs in with the stored username/password instead,
keeps the session token in memory, and re-logs in once, transparently, on
any 401 -- so a day-to-day user never sees a credential error unless the
username/password themselves are actually wrong.

This only works against a *standalone* EchoMuse controller. Under the
official Home Assistant add-on (ECHOMUSE_HOME_ASSISTANT_INGRESS=true),
POST /api/auth/login is unreachable by design -- see this repo's README.
"""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any

import aiohttp

_LOGGER = logging.getLogger(__name__)

TIMEOUT = aiohttp.ClientTimeout(total=10)


class EchoMuseWledError(Exception):
    """Base class for every error this client raises."""


class EchoMuseWledConnectionError(EchoMuseWledError):
    """The host/port could not be reached at all."""


class EchoMuseWledAuthError(EchoMuseWledError):
    """The username/password were rejected."""


class EchoMuseWledForbiddenError(EchoMuseWledError):
    """Login succeeded, but the account isn't an admin."""


class EchoMuseWledDeviceNotFoundError(EchoMuseWledError):
    """The device_id doesn't exist on this controller."""


class EchoMuseWledDeviceOfflineError(EchoMuseWledError):
    """The device exists but isn't connected to the controller right now."""


class EchoMuseWledEffectError(EchoMuseWledError):
    """The controller rejected the effect itself (e.g. unknown name)."""


@dataclass
class EchoMuseWledClient:
    session: aiohttp.ClientSession
    host: str
    port: int
    device_id: str
    username: str
    password: str
    _token: str | None = field(default=None, repr=False, compare=False)
    _role: str | None = field(default=None, repr=False, compare=False)

    @property
    def _base(self) -> str:
        return f"http://{self.host}:{self.port}"

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self._token}"} if self._token else {}

    async def _request(
        self, method: str, path: str, *, json: dict | None = None,
        _retried: bool = False,
    ) -> dict[str, Any]:
        url = f"{self._base}{path}"
        try:
            async with self.session.request(
                method, url, json=json, headers=self._headers(), timeout=TIMEOUT
            ) as resp:
                if resp.status == 401 and not _retried and self._token is not None:
                    # Session likely expired (30-day default) -- log in again
                    # once and retry this same call, transparently.
                    _LOGGER.debug("Session expired, re-authenticating")
                    await self.login()
                    return await self._request(method, path, json=json, _retried=True)
                body = await resp.json()
                if resp.status in (401, 403) and path == "/api/auth/login":
                    raise EchoMuseWledAuthError(body.get("error", "Invalid credentials"))
                if resp.status in (401, 403):
                    raise EchoMuseWledForbiddenError(
                        body.get("error", "Admin access required"))
                if resp.status == 404:
                    raise EchoMuseWledDeviceNotFoundError(
                        body.get("error", f"No device: {self.device_id}"))
                if resp.status == 409:
                    raise EchoMuseWledDeviceOfflineError(
                        body.get("error", f"{self.device_id} is not connected"))
                if resp.status == 400:
                    raise EchoMuseWledEffectError(body.get("error", "Bad request"))
                resp.raise_for_status()
                return body
        except asyncio.TimeoutError as err:
            raise EchoMuseWledConnectionError(
                f"Timed out reaching {self.host}:{self.port}") from err
        except aiohttp.ClientConnectorError as err:
            raise EchoMuseWledConnectionError(
                f"Could not reach controller at {self.host}:{self.port}") from err

    async def login(self) -> str:
        """POST /api/auth/login. Raises EchoMuseWledAuthError on bad creds."""
        data = await self._request(
            "POST", "/api/auth/login",
            json={"username": self.username, "password": self.password},
        )
        self._token, self._role = data["token"], data["role"]
        return self._role

    async def whoami(self) -> dict:
        """GET /api/auth/me -- confirms the session is live and returns the role."""
        return await self._request("GET", "/api/auth/me")

    async def ensure_admin(self) -> None:
        """Log in if needed, and raise EchoMuseWledForbiddenError if the
        account isn't an admin -- admin is required for the wled_effect route."""
        if self._token is None:
            await self.login()
        me = await self.whoami()
        if me["role"] != "admin":
            raise EchoMuseWledForbiddenError(
                f"{self.username!r} is signed in as {me['role']!r}, not admin")

    async def get_device(self) -> dict:
        """GET /api/devices/{device_id} -- also confirms it exists."""
        return await self._request("GET", f"/api/devices/{self.device_id}")

    async def is_connected(self) -> bool:
        try:
            device = await self.get_device()
        except EchoMuseWledError:
            return False
        return bool(device.get("connected"))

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
        data = await self._request(
            "POST", f"/api/devices/{self.device_id}/wled_effect", json=body)
        return bool(data.get("started"))

    async def stop_effect(self) -> bool:
        data = await self._request(
            "DELETE", f"/api/devices/{self.device_id}/wled_effect")
        return bool(data.get("stopped"))
