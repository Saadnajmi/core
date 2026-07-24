"""Sensor platform for the KEF integration."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import override

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    EntityCategory,
    UnitOfFrequency,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.typing import StateType

from . import KefConfigEntry
from .coordinator import KefCoordinator, KefData
from .entity import KefEntity

PARALLEL_UPDATES = 0


@dataclass(kw_only=True, frozen=True)
class KefSensorEntityDescription(SensorEntityDescription):
    """Describe a KEF sensor."""

    value_fn: Callable[[KefData], StateType]


SENSORS: tuple[KefSensorEntityDescription, ...] = (
    KefSensorEntityDescription(
        key="audio_codec",
        translation_key="audio_codec",
        value_fn=lambda data: data.audio_codec,
    ),
    KefSensorEntityDescription(
        key="sample_rate",
        translation_key="sample_rate",
        native_unit_of_measurement=UnitOfFrequency.HERTZ,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.sample_rate,
    ),
    KefSensorEntityDescription(
        key="audio_channels",
        translation_key="audio_channels",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.audio_channels,
    ),
    KefSensorEntityDescription(
        key="media_service",
        translation_key="media_service",
        value_fn=lambda data: data.media_service,
    ),
    KefSensorEntityDescription(
        key="wifi_signal",
        translation_key="wifi_signal",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.wifi_signal,
    ),
    KefSensorEntityDescription(
        key="wifi_ssid",
        translation_key="wifi_ssid",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.wifi_ssid,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: KefConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up KEF sensors."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(KefSensor(coordinator, description) for description in SENSORS)


class KefSensor(KefEntity, SensorEntity):
    """Representation of a KEF sensor."""

    entity_description: KefSensorEntityDescription

    def __init__(
        self,
        coordinator: KefCoordinator,
        description: KefSensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.config_entry.unique_id}_{description.key}"

    @property
    @override
    def native_value(self) -> StateType:
        """Return the sensor value."""
        return self.entity_description.value_fn(self.coordinator.data)
