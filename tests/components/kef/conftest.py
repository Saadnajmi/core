"""Fixtures for the KEF integration tests."""

import asyncio
from collections.abc import Generator
from unittest.mock import AsyncMock, patch

import pytest

from homeassistant.components.kef.const import DOMAIN
from homeassistant.components.kef.kef_client import (
    KefDeviceInfo,
    KefDspState,
    KefSpeakerState,
)
from homeassistant.const import CONF_HOST

from tests.common import MockConfigEntry

HOST = "192.168.1.100"
MAC_ADDRESS = "AA:BB:CC:DD:EE:FF"


class FakeKefClient:
    """Fake KEF client."""

    def __init__(self) -> None:
        """Initialize the fake client."""
        self.device_info = KefDeviceInfo(
            mac_address=MAC_ADDRESS,
            speaker_name="XIO Test",
            speaker_model="XIO",
            firmware_version="1.2.3",
        )
        self.state = KefSpeakerState(
            source="wifi",
            volume=35,
            is_muted=False,
            is_playing=True,
            media_title="Test track",
            media_artist="Test artist",
            media_album="Test album",
            media_image_url="http://example.com/image.jpg",
            media_service="Spotify",
            audio_codec="FLAC",
            sample_rate=96000,
            audio_channels=2,
        )
        self.dsp_state = KefDspState(
            sound_profile="default",
            profile_name="Living room",
            dialogue_mode=True,
            bass_extension="standard",
            wall_mode=False,
            desk_mode=True,
            sub_out=True,
            sub_gain=2,
            treble=0.5,
        )
        self.wifi_info = {"ssid": "Test WiFi", "signal": -45, "frequency": 5}

        self.get_device_info = AsyncMock(return_value=self.device_info)
        self.get_state = AsyncMock(side_effect=lambda: self.state)
        self.get_dsp_state = AsyncMock(side_effect=lambda: self.dsp_state)
        self.get_wifi_info = AsyncMock(side_effect=lambda: self.wifi_info)
        self.set_source = AsyncMock()
        self.power_on = AsyncMock()
        self.power_off = AsyncMock()
        self.set_volume = AsyncMock()
        self.set_mute = AsyncMock()
        self.play_pause = AsyncMock()
        self.next_track = AsyncMock()
        self.previous_track = AsyncMock()
        self.subscribe_events = AsyncMock(return_value="test-queue")

    async def poll_events(self, timeout: int = 10) -> dict:
        """Wait for fake events until the coordinator is unloaded."""
        await asyncio.Event().wait()
        return {}


@pytest.fixture
def mock_client() -> Generator[FakeKefClient]:
    """Patch the KEF client constructor."""
    client = FakeKefClient()
    with patch(
        "homeassistant.components.kef.kef_client.KefClient", return_value=client
    ):
        yield client


@pytest.fixture
def mock_config_entry() -> MockConfigEntry:
    """Return a KEF config entry."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="XIO Test",
        data={CONF_HOST: HOST, "model": "XIO"},
        unique_id=MAC_ADDRESS,
    )


@pytest.fixture
def mock_setup_entry() -> Generator[AsyncMock]:
    """Mock config entry setup."""
    with patch(
        "homeassistant.components.kef.async_setup_entry",
        return_value=True,
    ) as setup_entry:
        yield setup_entry
