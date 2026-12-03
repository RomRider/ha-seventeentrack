"""Support for package tracking sensors from 17track.net."""

from typing import Any, override

from homeassistant.components import persistent_notification
from homeassistant.components.sensor import SensorEntity
from homeassistant.const import ATTR_FRIENDLY_NAME, ATTR_LOCATION
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.typing import StateType
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import slugify

from .const import (
    ATTR_DESTINATION_COUNTRY,
    ATTR_INFO_TEXT,
    ATTR_ORIGIN_COUNTRY,
    ATTR_PACKAGE_TYPE,
    ATTR_PACKAGES,
    ATTR_STATUS,
    ATTR_TIMESTAMP,
    ATTR_TRACKING_INFO_LANGUAGE,
    ATTR_TRACKING_NUMBER,
    ATTRIBUTION,
    DOMAIN,
    ENTITY_ID_TEMPLATE,
    LOGGER,
    NOTIFICATION_DELIVERED_ID,
    NOTIFICATION_DELIVERED_MESSAGE,
    NOTIFICATION_DELIVERED_TITLE,
    UNIQUE_ID_TEMPLATE,
    VALUE_DELIVERED,
)
from .coordinator import SeventeenTrackConfigEntry, SeventeenTrackCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: SeventeenTrackConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up a 17Track sensor entry."""

    coordinator = config_entry.runtime_data

    async_add_entities(
        SeventeenTrackSummarySensor(status, coordinator)
        for status, summary_data in coordinator.data.summary.items()
    )

    registry = er.async_get(hass)
    unique_id_prefix = UNIQUE_ID_TEMPLATE.format(coordinator.account_id, "")
    added: set[str] = set()
    # Packages seen undelivered, so a delivery notification is only raised on
    # the transition to delivered (not on every refresh / restart).
    undelivered: set[str] | None = None

    @callback
    def _async_sync_package_entities() -> None:
        nonlocal undelivered
        live = coordinator.data.live_packages

        delivered_now = {
            number for number, pkg in live.items() if pkg.status == VALUE_DELIVERED
        }
        if undelivered is not None:
            for number in delivered_now & undelivered:
                notify_delivered(hass, live[number].friendly_name, number)
        undelivered = set(live) - delivered_now

        wanted = {
            number
            for number in live
            if coordinator.show_delivered or number not in delivered_now
        }

        # Remove entities of packages that are gone (archived, deleted, or
        # delivered while delivered packages are hidden), including ones left
        # over from before a restart.
        for reg_entry in er.async_entries_for_config_entry(
            registry, config_entry.entry_id
        ):
            if (
                reg_entry.domain == "sensor"
                and reg_entry.unique_id.startswith(unique_id_prefix)
                and reg_entry.unique_id.removeprefix(unique_id_prefix) not in wanted
            ):
                registry.async_remove(reg_entry.entity_id)
        added.intersection_update(wanted)

        if new := wanted - added:
            added.update(new)
            async_add_entities(
                SeventeenTrackPackageSensor(coordinator, number) for number in new
            )

    # Package sensors used to get their entity ID from the package name; move
    # them to the tracking-number one. Done once at setup, so IDs the user
    # changed by hand afterwards are left alone.
    for reg_entry in er.async_entries_for_config_entry(registry, config_entry.entry_id):
        if reg_entry.domain == "sensor" and reg_entry.unique_id.startswith(
            unique_id_prefix
        ):
            _async_migrate_entity_id(registry, reg_entry, unique_id_prefix)

    _async_sync_package_entities()
    config_entry.async_on_unload(
        coordinator.async_add_listener(_async_sync_package_entities)
    )


class SeventeenTrackSensor(CoordinatorEntity[SeventeenTrackCoordinator], SensorEntity):
    """Define a 17Track sensor."""

    _attr_attribution = ATTRIBUTION
    _attr_has_entity_name = True

    def __init__(self, coordinator: SeventeenTrackCoordinator) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.account_id)},
            entry_type=DeviceEntryType.SERVICE,
            name="17Track",
        )


class SeventeenTrackSummarySensor(SeventeenTrackSensor):
    """Define a summary sensor."""

    _attr_native_unit_of_measurement = "packages"

    def __init__(
        self,
        status: str,
        coordinator: SeventeenTrackCoordinator,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._status = status
        self._attr_translation_key = status
        self._attr_unique_id = f"summary_{coordinator.account_id}_{status}"

    @property
    @override
    def available(self) -> bool:
        """Return whether the entity is available."""
        return super().available and self._status in self.coordinator.data.summary

    @property
    @override
    def native_value(self) -> StateType:
        """Return the state of the sensor."""
        return self.coordinator.data.summary[self._status]["quantity"]

    @property
    @override
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return the packages in this state."""
        if self._status not in self.coordinator.data.summary:
            return None
        packages = self.coordinator.data.summary[self._status]["packages"]
        return {
            ATTR_PACKAGES: [
                {
                    ATTR_TRACKING_NUMBER: package.tracking_number,
                    ATTR_LOCATION: package.location,
                    ATTR_STATUS: package.status,
                    ATTR_TIMESTAMP: package.timestamp,
                    ATTR_INFO_TEXT: package.info_text,
                    ATTR_FRIENDLY_NAME: package.friendly_name,
                }
                for package in packages
            ]
        }


class SeventeenTrackPackageSensor(SeventeenTrackSensor):
    """Define an individual package sensor."""

    _attr_translation_key = "package"

    def __init__(
        self,
        coordinator: SeventeenTrackCoordinator,
        tracking_number: str,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._tracking_number = tracking_number
        # Entity ID from the tracking number (unique), not the package name.
        self.entity_id = package_entity_id(tracking_number)
        self._attr_unique_id = UNIQUE_ID_TEMPLATE.format(
            coordinator.account_id, tracking_number
        )
        package = coordinator.data.live_packages[tracking_number]
        self._attr_translation_placeholders = {
            "name": package.friendly_name or tracking_number
        }

    @property
    @override
    def available(self) -> bool:
        """Return whether the entity is available."""
        return (
            super().available
            and self._tracking_number in self.coordinator.data.live_packages
        )

    @property
    @override
    def native_value(self) -> StateType:
        """Return the state."""
        return self.coordinator.data.live_packages[self._tracking_number].status

    @property
    @override
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return the state attributes."""
        package = self.coordinator.data.live_packages.get(self._tracking_number)
        if package is None:
            return None
        return {
            ATTR_DESTINATION_COUNTRY: package.destination_country,
            ATTR_INFO_TEXT: package.info_text,
            ATTR_TIMESTAMP: package.timestamp,
            ATTR_LOCATION: package.location,
            ATTR_ORIGIN_COUNTRY: package.origin_country,
            ATTR_PACKAGE_TYPE: package.package_type,
            ATTR_TRACKING_INFO_LANGUAGE: package.tracking_info_language,
            ATTR_TRACKING_NUMBER: package.tracking_number,
        }


def package_entity_id(tracking_number: str) -> str:
    """Return the entity ID of a package sensor."""
    return ENTITY_ID_TEMPLATE.format(slugify(tracking_number))


@callback
def _async_migrate_entity_id(
    registry: er.EntityRegistry, reg_entry: er.RegistryEntry, unique_id_prefix: str
) -> None:
    """Rename a package sensor created with a name-based entity ID."""
    wanted_id = package_entity_id(reg_entry.unique_id.removeprefix(unique_id_prefix))
    # Only touch IDs that still look auto-generated; leave custom ones alone.
    if reg_entry.entity_id == wanted_id or not reg_entry.entity_id.startswith(
        ENTITY_ID_TEMPLATE.format("")
    ):
        return
    if registry.async_get(wanted_id) is not None:
        LOGGER.warning(
            "Can't rename %s to %s: that entity ID is already taken",
            reg_entry.entity_id,
            wanted_id,
        )
        return
    LOGGER.info("Renaming %s to %s", reg_entry.entity_id, wanted_id)
    registry.async_update_entity(reg_entry.entity_id, new_entity_id=wanted_id)


@callback
def notify_delivered(
    hass: HomeAssistant, friendly_name: str | None, tracking_number: str
) -> None:
    """Notify when package is delivered."""
    LOGGER.debug("Package delivered: %s", tracking_number)

    identification = friendly_name or tracking_number
    persistent_notification.async_create(
        hass,
        NOTIFICATION_DELIVERED_MESSAGE.format(identification, tracking_number),
        title=NOTIFICATION_DELIVERED_TITLE.format(identification),
        notification_id=NOTIFICATION_DELIVERED_ID.format(tracking_number),
    )
