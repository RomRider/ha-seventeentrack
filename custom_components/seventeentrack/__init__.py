"""The seventeentrack component."""

from pyseventeentrack import Client as SeventeenTrackClient
from pyseventeentrack.errors import SeventeenTrackError

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_create_clientsession
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN
from .coordinator import SeventeenTrackConfigEntry, SeventeenTrackCoordinator
from .services import async_setup_services

PLATFORMS: list[Platform] = [Platform.SENSOR]

CONFIG_SCHEMA = cv.empty_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the 17Track component."""

    async_setup_services(hass)

    return True


async def async_setup_entry(
    hass: HomeAssistant, entry: SeventeenTrackConfigEntry
) -> None:
    """Set up 17Track from a config entry."""

    session = async_create_clientsession(hass)
    client = SeventeenTrackClient(session=session)

    seventeen_coordinator = SeventeenTrackCoordinator(hass, entry, client)

    try:
        await seventeen_coordinator.async_login()
    except SeventeenTrackError as err:
        raise ConfigEntryNotReady(f"Unable to log in to 17track: {err}") from err
    seventeen_coordinator.account_id = client.profile.account_id

    await seventeen_coordinator.async_config_entry_first_refresh()

    entry.runtime_data = seventeen_coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)


async def async_unload_entry(
    hass: HomeAssistant, entry: SeventeenTrackConfigEntry
) -> bool:
    """Unload a config entry (needed for reloads and options changes)."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
