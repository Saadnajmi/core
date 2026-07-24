"""The KEF integration."""

from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import aiohttp_client

from . import kef_client
from .coordinator import KefCoordinator
from .kef_client import KefClient, KefConnectionError

PLATFORMS = [Platform.MEDIA_PLAYER, Platform.SENSOR]


@dataclass
class KefRuntimeData:
    """Runtime data for a KEF config entry."""

    client: KefClient
    coordinator: KefCoordinator


type KefConfigEntry = ConfigEntry[KefRuntimeData]


async def async_setup_entry(hass: HomeAssistant, entry: KefConfigEntry) -> bool:
    """Set up KEF from a config entry."""
    client = kef_client.KefClient(
        entry.data[CONF_HOST], aiohttp_client.async_get_clientsession(hass)
    )
    try:
        device_info = await client.get_device_info()
    except KefConnectionError as err:
        raise ConfigEntryNotReady from err
    coordinator = KefCoordinator(hass, entry, client, device_info)
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = KefRuntimeData(client, coordinator)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: KefConfigEntry) -> bool:
    """Unload a KEF config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
