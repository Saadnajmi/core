"""Tests for the KEF media player."""

from dataclasses import replace

import pytest

from homeassistant.components.kef.kef_client import KefSpeakerState
from homeassistant.components.media_player import (
    ATTR_INPUT_SOURCE,
    ATTR_MEDIA_ALBUM_NAME,
    ATTR_MEDIA_ARTIST,
    ATTR_MEDIA_TITLE,
    ATTR_MEDIA_VOLUME_LEVEL,
    ATTR_MEDIA_VOLUME_MUTED,
    DOMAIN as MEDIA_PLAYER_DOMAIN,
    SERVICE_MEDIA_NEXT_TRACK,
    SERVICE_MEDIA_PAUSE,
    SERVICE_MEDIA_PLAY,
    SERVICE_MEDIA_PREVIOUS_TRACK,
    SERVICE_SELECT_SOURCE,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    SERVICE_VOLUME_MUTE,
    SERVICE_VOLUME_SET,
)
from homeassistant.const import ATTR_ENTITY_ID, STATE_OFF, STATE_ON, STATE_PLAYING
from homeassistant.core import HomeAssistant

from .conftest import FakeKefClient

from tests.common import MockConfigEntry

ENTITY_ID = "media_player.xio_test"


@pytest.mark.parametrize(
    ("speaker_state", "expected_state"),
    [
        (
            KefSpeakerState(
                source="standby",
                volume=35,
                is_muted=False,
                is_playing=False,
            ),
            STATE_OFF,
        ),
        (
            KefSpeakerState(
                source="wifi",
                volume=35,
                is_muted=False,
                is_playing=False,
            ),
            STATE_ON,
        ),
        (
            KefSpeakerState(
                source="wifi",
                volume=35,
                is_muted=False,
                is_playing=True,
            ),
            STATE_PLAYING,
        ),
    ],
)
async def test_state_mapping(
    hass: HomeAssistant,
    mock_client: FakeKefClient,
    mock_config_entry: MockConfigEntry,
    speaker_state: KefSpeakerState,
    expected_state: str,
) -> None:
    """Test media player state mapping."""
    mock_client.state = speaker_state
    mock_config_entry.add_to_hass(hass)

    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    state = hass.states.get(ENTITY_ID)
    assert state is not None
    assert state.state == expected_state


async def test_media_player_attributes(
    hass: HomeAssistant,
    mock_client: FakeKefClient,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test media player attributes."""
    mock_config_entry.add_to_hass(hass)

    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    state = hass.states.get(ENTITY_ID)
    assert state is not None
    assert state.attributes[ATTR_MEDIA_VOLUME_LEVEL] == 0.35
    assert state.attributes[ATTR_MEDIA_VOLUME_MUTED] is False
    assert state.attributes[ATTR_INPUT_SOURCE] == "Wifi"
    assert state.attributes[ATTR_MEDIA_TITLE] == "Test track"
    assert state.attributes[ATTR_MEDIA_ARTIST] == "Test artist"
    assert state.attributes[ATTR_MEDIA_ALBUM_NAME] == "Test album"
    assert state.attributes["sound_profile"] == "default"


async def test_media_player_controls(
    hass: HomeAssistant,
    mock_client: FakeKefClient,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test media player controls through Home Assistant services."""
    mock_client.state = replace(mock_client.state, is_playing=False)
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    await hass.services.async_call(
        MEDIA_PLAYER_DOMAIN,
        SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: ENTITY_ID},
        blocking=True,
    )
    await hass.services.async_call(
        MEDIA_PLAYER_DOMAIN,
        SERVICE_TURN_OFF,
        {ATTR_ENTITY_ID: ENTITY_ID},
        blocking=True,
    )
    await hass.services.async_call(
        MEDIA_PLAYER_DOMAIN,
        SERVICE_VOLUME_SET,
        {ATTR_ENTITY_ID: ENTITY_ID, ATTR_MEDIA_VOLUME_LEVEL: 0.42},
        blocking=True,
    )
    await hass.services.async_call(
        MEDIA_PLAYER_DOMAIN,
        SERVICE_VOLUME_MUTE,
        {ATTR_ENTITY_ID: ENTITY_ID, ATTR_MEDIA_VOLUME_MUTED: True},
        blocking=True,
    )
    await hass.services.async_call(
        MEDIA_PLAYER_DOMAIN,
        SERVICE_SELECT_SOURCE,
        {ATTR_ENTITY_ID: ENTITY_ID, ATTR_INPUT_SOURCE: "Bluetooth"},
        blocking=True,
    )
    await hass.services.async_call(
        MEDIA_PLAYER_DOMAIN,
        SERVICE_MEDIA_PLAY,
        {ATTR_ENTITY_ID: ENTITY_ID},
        blocking=True,
    )
    await hass.services.async_call(
        MEDIA_PLAYER_DOMAIN,
        SERVICE_MEDIA_NEXT_TRACK,
        {ATTR_ENTITY_ID: ENTITY_ID},
        blocking=True,
    )
    await hass.services.async_call(
        MEDIA_PLAYER_DOMAIN,
        SERVICE_MEDIA_PREVIOUS_TRACK,
        {ATTR_ENTITY_ID: ENTITY_ID},
        blocking=True,
    )

    coordinator = mock_config_entry.runtime_data.coordinator
    coordinator.async_set_updated_data(replace(coordinator.data, is_playing=True))
    await hass.services.async_call(
        MEDIA_PLAYER_DOMAIN,
        SERVICE_MEDIA_PAUSE,
        {ATTR_ENTITY_ID: ENTITY_ID},
        blocking=True,
    )

    mock_client.power_on.assert_awaited_once()
    mock_client.power_off.assert_awaited_once()
    mock_client.set_volume.assert_awaited_once_with(42)
    mock_client.set_mute.assert_awaited_once_with(True)
    mock_client.set_source.assert_awaited_once_with("bluetooth")
    assert mock_client.play_pause.await_count == 2
    mock_client.next_track.assert_awaited_once()
    mock_client.previous_track.assert_awaited_once()
