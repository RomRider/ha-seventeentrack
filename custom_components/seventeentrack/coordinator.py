"""Coordinator for 17Track."""

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any, override

from pyseventeentrack import Client as SeventeenTrackClient
from pyseventeentrack.errors import (
    NotLoggedInError,
    RequestError,
    SeventeenTrackError,
)
from pyseventeentrack.package import Package

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import slugify

from .const import (
    CONF_SHOW_ARCHIVED,
    CONF_SHOW_DELIVERED,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    LOGGER,
)

type SeventeenTrackConfigEntry = ConfigEntry[SeventeenTrackCoordinator]

# Errors after which the 17track session is assumed to be stale. The login
# cookies expire after a while and the buyer API then answers with a non-zero
# code (NotLoggedInError) or an HTTP error (RequestError); the upstream
# integration never logged in again, so updates failed until HA restarted.
_SESSION_ERRORS = (NotLoggedInError, RequestError)


class SeventeenTrackLoginError(SeventeenTrackError):
    """Raised when 17track rejects the stored credentials."""


@dataclass
class SeventeenTrackData:
    """Class for handling the data retrieval."""

    summary: dict[str, dict[str, Any]]
    live_packages: dict[str, Package]


class SeventeenTrackCoordinator(DataUpdateCoordinator[SeventeenTrackData]):
    """Class to manage fetching 17Track data."""

    config_entry: SeventeenTrackConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: SeventeenTrackConfigEntry,
        client: SeventeenTrackClient,
    ) -> None:
        """Initialize."""
        super().__init__(
            hass,
            LOGGER,
            config_entry=config_entry,
            name=DOMAIN,
            update_interval=DEFAULT_SCAN_INTERVAL,
        )
        self.show_delivered = self.config_entry.options[CONF_SHOW_DELIVERED]
        self.account_id = client.profile.account_id

        self.show_archived = self.config_entry.options[CONF_SHOW_ARCHIVED]
        self.client = client
        self._login_lock = asyncio.Lock()

    async def async_login(self) -> None:
        """Log in to 17track, raising if the credentials are rejected."""
        async with self._login_lock:
            if not await self.client.profile.login(
                self.config_entry.data[CONF_USERNAME],
                self.config_entry.data[CONF_PASSWORD],
            ):
                raise SeventeenTrackLoginError("17track rejected the login")

    async def async_call[T](self, func: Callable[[], Awaitable[T]]) -> T:
        """Call the 17track API, logging in again once if the session expired."""
        try:
            return await func()
        except _SESSION_ERRORS as err:
            LOGGER.debug("17track request failed (%s), logging in again", err)
        await self.async_login()
        return await func()

    @override
    async def _async_update_data(self) -> SeventeenTrackData:
        """Fetch data from 17Track API."""

        try:
            summary = await self.async_call(
                lambda: self.client.profile.summary(show_archived=self.show_archived)
            )
            live_packages = set(
                await self.async_call(
                    lambda: self.client.profile.packages(
                        show_archived=self.show_archived
                    )
                )
            )
        except SeventeenTrackError as err:
            raise UpdateFailed(err) from err

        summary_dict = {}
        live_packages_dict = {}

        for status, quantity in summary.items():
            summary_dict[slugify(status)] = {
                "quantity": quantity,
                "packages": [],
                "status_name": status,
            }

        for package in live_packages:
            live_packages_dict[package.tracking_number] = package
            summary_value = summary_dict.get(slugify(package.status))
            if summary_value:
                summary_value["packages"].append(package)

        return SeventeenTrackData(
            summary=summary_dict, live_packages=live_packages_dict
        )
