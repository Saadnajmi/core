"""Tests for KEF config entry setup."""

from homeassistant.components.kef.kef_client import KefConnectionError
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant

from .conftest import FakeKefClient

from tests.common import MockConfigEntry


async def test_setup_entry(
    hass: HomeAssistant,
    mock_client: FakeKefClient,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test setting up a KEF config entry."""
    mock_config_entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_config_entry.state is ConfigEntryState.LOADED
    assert hass.states.get("media_player.xio_test") is not None
    assert len(hass.states.async_entity_ids("sensor")) == 4
    assert mock_config_entry.runtime_data.client is mock_client


async def test_unload_entry(
    hass: HomeAssistant,
    mock_client: FakeKefClient,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test unloading a KEF config entry."""
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert await hass.config_entries.async_unload(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_config_entry.state is ConfigEntryState.NOT_LOADED


async def test_setup_entry_not_ready(
    hass: HomeAssistant,
    mock_client: FakeKefClient,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test setup retries when the speaker is unavailable."""
    mock_client.get_device_info.side_effect = KefConnectionError
    mock_config_entry.add_to_hass(hass)

    assert not await hass.config_entries.async_setup(mock_config_entry.entry_id)

    assert mock_config_entry.state is ConfigEntryState.SETUP_RETRY
