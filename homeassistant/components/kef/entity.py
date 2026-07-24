"""Base entity for the KEF integration."""

from homeassistant.helpers.device_registry import CONNECTION_NETWORK_MAC, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import KefCoordinator


class KefEntity(CoordinatorEntity[KefCoordinator]):
    """Base KEF entity."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: KefCoordinator) -> None:
        """Initialize a KEF entity."""
        super().__init__(coordinator)
        entry = coordinator.config_entry
        assert entry.unique_id is not None
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.unique_id)},
            manufacturer="KEF",
            model=coordinator.device_info.speaker_model,
            name=entry.title,
            sw_version=coordinator.device_info.firmware_version,
            connections={(CONNECTION_NETWORK_MAC, entry.unique_id)},
        )
