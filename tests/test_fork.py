"""Tests for the fixes in this fork."""

from unittest.mock import AsyncMock

from freezegun.api import FrozenDateTimeFactory
from pyseventeentrack.errors import NotLoggedInError
from pytest_homeassistant.common import MockConfigEntry

from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from . import goto_future, init_integration
from .conftest import get_package

PACKAGE_ENTITY_ID = "sensor.17track_package_456"
IN_TRANSIT_ENTITY_ID = "sensor.17track_in_transit"


async def test_package_sensor_created(
    hass: HomeAssistant,
    mock_seventeentrack: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """A sensor is created per package, with its details."""
    mock_seventeentrack.return_value.profile.packages.return_value = [
        get_package(status=10)
    ]
    await init_integration(hass, mock_config_entry)

    state = hass.states.get(PACKAGE_ENTITY_ID)
    assert state is not None
    assert state.state == "In Transit"
    assert state.attributes["tracking_number"] == "456"
    assert state.attributes["location"] == "location 1"
    assert state.attributes["info_text"] == "info text 1"
    assert state.attributes["friendly_name"] == "17Track Package friendly name 1"

    in_transit = hass.states.get(IN_TRANSIT_ENTITY_ID)
    assert [p["tracking_number"] for p in in_transit.attributes["packages"]] == [
        "456"
    ]


async def test_package_sensor_added_and_removed(
    hass: HomeAssistant,
    mock_seventeentrack: AsyncMock,
    mock_config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Package sensors follow the account's package list."""
    await init_integration(hass, mock_config_entry)
    assert hass.states.get(PACKAGE_ENTITY_ID) is None

    mock_seventeentrack.return_value.profile.packages.return_value = [
        get_package(status=10)
    ]
    await goto_future(hass, freezer)
    assert hass.states.get(PACKAGE_ENTITY_ID).state == "In Transit"

    mock_seventeentrack.return_value.profile.packages.return_value = []
    await goto_future(hass, freezer)
    assert hass.states.get(PACKAGE_ENTITY_ID) is None

    # It can come back (e.g. unarchived).
    mock_seventeentrack.return_value.profile.packages.return_value = [
        get_package(status=10)
    ]
    await goto_future(hass, freezer)
    assert hass.states.get(PACKAGE_ENTITY_ID).state == "In Transit"


async def test_delivered_hidden_and_notified(
    hass: HomeAssistant,
    mock_seventeentrack: AsyncMock,
    mock_config_entry_with_default_options: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """With show_delivered off, a delivered package is removed and notified once."""
    mock_seventeentrack.return_value.profile.packages.return_value = [
        get_package(status=10)
    ]
    await init_integration(hass, mock_config_entry_with_default_options)
    assert hass.states.get(PACKAGE_ENTITY_ID).state == "In Transit"

    mock_seventeentrack.return_value.profile.packages.return_value = [
        get_package(status=40)
    ]
    await goto_future(hass, freezer)
    assert hass.states.get(PACKAGE_ENTITY_ID) is None
    notes = persistent_notification._async_get_or_create_notifications(hass)
    assert "package_delivered_456" in notes
    del notes["package_delivered_456"]

    # Still delivered on the next refresh: no new notification.
    await goto_future(hass, freezer)
    assert "package_delivered_456" not in notes


async def test_delivered_not_notified_on_startup(
    hass: HomeAssistant,
    mock_seventeentrack: AsyncMock,
    mock_config_entry_with_default_options: MockConfigEntry,
) -> None:
    """Packages already delivered at startup don't raise a notification."""
    mock_seventeentrack.return_value.profile.packages.return_value = [
        get_package(status=40)
    ]
    await init_integration(hass, mock_config_entry_with_default_options)
    notes = persistent_notification._async_get_or_create_notifications(hass)
    assert "package_delivered_456" not in notes
    assert hass.states.get(PACKAGE_ENTITY_ID) is None


async def test_relogin_when_session_expires(
    hass: HomeAssistant,
    mock_seventeentrack: AsyncMock,
    mock_config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """An expired session triggers a new login instead of failing forever."""
    profile = mock_seventeentrack.return_value.profile
    await init_integration(hass, mock_config_entry)
    assert profile.login.await_count == 1

    summary = profile.summary.return_value
    profile.summary.side_effect = [NotLoggedInError("expired"), summary]
    await goto_future(hass, freezer)

    assert profile.login.await_count == 2
    assert hass.states.get(IN_TRANSIT_ENTITY_ID).state == "0"


async def test_relogin_rejected_marks_unavailable(
    hass: HomeAssistant,
    mock_seventeentrack: AsyncMock,
    mock_config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """If logging in again fails, the update fails and is retried later."""
    profile = mock_seventeentrack.return_value.profile
    await init_integration(hass, mock_config_entry)

    profile.summary.side_effect = NotLoggedInError("expired")
    profile.login.return_value = False
    await goto_future(hass, freezer)
    assert hass.states.get(IN_TRANSIT_ENTITY_ID).state == STATE_UNAVAILABLE

    profile.summary.side_effect = None
    profile.login.return_value = True
    await goto_future(hass, freezer)
    assert hass.states.get(IN_TRANSIT_ENTITY_ID).state == "0"


async def test_unload_and_options_reload(
    hass: HomeAssistant,
    mock_seventeentrack: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """The entry can be unloaded, and options changes reload it."""
    await init_integration(hass, mock_config_entry)
    assert mock_config_entry.state is ConfigEntryState.LOADED

    result = await hass.config_entries.options.async_init(mock_config_entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"show_archived": True, "show_delivered": False}
    )
    await hass.async_block_till_done()
    assert mock_config_entry.state is ConfigEntryState.LOADED
    assert mock_config_entry.runtime_data.show_delivered is False
    assert mock_config_entry.runtime_data.show_archived is True

    assert await hass.config_entries.async_unload(mock_config_entry.entry_id)
    assert mock_config_entry.state is ConfigEntryState.NOT_LOADED


async def test_package_entity_id_uses_tracking_number(
    hass: HomeAssistant,
    mock_seventeentrack: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """The entity ID comes from the tracking number; the name stays friendly."""
    mock_seventeentrack.return_value.profile.packages.return_value = [
        get_package(tracking_number="LX-123.FR", status=10),
        get_package(tracking_number="789", friendly_name="friendly name 1", status=10),
    ]
    await init_integration(hass, mock_config_entry)

    first = hass.states.get("sensor.17track_package_lx_123_fr")
    second = hass.states.get("sensor.17track_package_789")
    assert first is not None
    assert second is not None
    # Same friendly name, distinct entity IDs.
    assert first.name == second.name == "17Track Package friendly name 1"


async def test_name_based_entity_id_migrated(
    hass: HomeAssistant,
    mock_seventeentrack: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Package sensors created with a name-based ID are renamed at setup."""
    registry = er.async_get(hass)
    mock_config_entry.add_to_hass(hass)
    old = registry.async_get_or_create(
        "sensor",
        "seventeentrack",
        "package_1234_456",
        suggested_object_id="17track_package_friendly_name_1",
        config_entry=mock_config_entry,
    )
    custom = registry.async_get_or_create(
        "sensor",
        "seventeentrack",
        "package_1234_789",
        suggested_object_id="my_headphones",
        config_entry=mock_config_entry,
    )
    assert old.entity_id == "sensor.17track_package_friendly_name_1"

    mock_seventeentrack.return_value.profile.packages.return_value = [
        get_package(tracking_number="456", status=10),
        get_package(tracking_number="789", status=10),
    ]
    await init_integration(hass, mock_config_entry)

    assert registry.async_get(old.entity_id) is None
    assert registry.async_get(PACKAGE_ENTITY_ID).unique_id == "package_1234_456"
    assert hass.states.get(PACKAGE_ENTITY_ID).state == "In Transit"
    # A user-chosen entity ID is left alone.
    assert registry.async_get(custom.entity_id).entity_id == "sensor.my_headphones"
    assert hass.states.get("sensor.my_headphones").state == "In Transit"
