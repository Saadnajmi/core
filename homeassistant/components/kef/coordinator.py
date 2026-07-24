"""Data coordinator for the KEF integration."""

import asyncio
from dataclasses import asdict, dataclass, replace
import logging
from typing import Any, override

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .kef_client import KefClient, KefConnectionError, KefDeviceInfo

_LOGGER = logging.getLogger(__name__)

_EVENT_SOURCE = "settings:/kef/play/physicalSource"
_EVENT_SPEAKER_STATUS = "settings:/kef/host/speakerStatus"
_EVENT_MUTE = "settings:/mediaPlayer/mute"
_EVENT_PLAYER = "player:player/data"
_EVENT_VOLUME = "player:volume"


@dataclass(frozen=True)
class KefData:
    """Combined KEF speaker, DSP, and network state."""

    source: str
    volume: int
    is_muted: bool
    is_playing: bool
    media_title: str | None = None
    media_artist: str | None = None
    media_album: str | None = None
    media_image_url: str | None = None
    media_service: str | None = None
    audio_codec: str | None = None
    sample_rate: int | None = None
    audio_channels: int | None = None
    sound_profile: str | None = None
    profile_name: str | None = None
    dialogue_mode: bool = False
    bass_extension: str | None = None
    wall_mode: bool = False
    desk_mode: bool = False
    sub_out: bool = False
    sub_gain: int = 0
    treble: float = 0.0
    wifi_signal: int | None = None
    wifi_ssid: str | None = None


class KefCoordinator(DataUpdateCoordinator[KefData]):
    """Coordinate KEF state updates."""

    config_entry: ConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: ConfigEntry,
        client: KefClient,
        device_info: KefDeviceInfo,
    ) -> None:
        """Initialize the coordinator."""
        self.client = client
        self.device_info = device_info
        super().__init__(
            hass,
            logger=_LOGGER,
            config_entry=config_entry,
            name=device_info.speaker_name,
        )

    @override
    async def _async_setup(self) -> None:
        try:
            self.async_set_updated_data(await self._async_fetch_data())
        except KefConnectionError as err:
            raise UpdateFailed(f"Unable to fetch KEF state: {err}") from err

        task = self.hass.async_create_background_task(
            self._async_poll_events(),
            name=f"kef.poll_events_{self.device_info.mac_address}",
        )

        def cancel_polling() -> None:
            task.cancel()

        self.config_entry.async_on_unload(cancel_polling)

    @override
    async def _async_update_data(self) -> KefData:
        return self.data

    async def _async_fetch_data(self) -> KefData:
        state, dsp, wifi = await asyncio.gather(
            self.client.get_state(),
            self.client.get_dsp_state(),
            self.client.get_wifi_info(),
        )
        return KefData(
            **asdict(state),
            **asdict(dsp),
            wifi_signal=wifi.get("signal"),
            wifi_ssid=wifi.get("ssid"),
        )

    async def _async_poll_events(self) -> None:
        """Continuously poll the speaker event queue."""
        while True:
            try:
                await self.client.subscribe_events()
                poll_count = 0
                while True:
                    events = await self.client.poll_events(timeout=10)
                    poll_count += 1
                    if events:
                        self.async_set_updated_data(
                            self._apply_events(self.data, events)
                        )
                    else:
                        await asyncio.sleep(1)

                    if poll_count >= 5:
                        self.async_set_updated_data(await self._async_fetch_data())
                        poll_count = 0
            except KefConnectionError as err:
                self.async_set_update_error(err)
                await asyncio.sleep(60)
            except asyncio.CancelledError:
                return

    def _apply_events(self, data: KefData, events: dict[str, Any]) -> KefData:
        """Apply incremental event data to the current state."""
        updates: dict[str, Any] = {}

        if (volume := events.get(_EVENT_VOLUME)) is not None:
            updates["volume"] = volume.get("i32_", data.volume)
        if (mute := events.get(_EVENT_MUTE)) is not None:
            updates["is_muted"] = mute.get("bool_", data.is_muted)
        if (source := events.get(_EVENT_SOURCE)) is not None:
            updates["source"] = source.get("kefPhysicalSource", data.source)
        if (status := events.get(_EVENT_SPEAKER_STATUS)) is not None:
            speaker_status = status.get(
                "kefSpeakerStatus", status.get("string_", status.get("status"))
            )
            if speaker_status in {"standby", "powerOff", "off"}:
                updates["source"] = "standby"
                updates["is_playing"] = False
        if (player := events.get(_EVENT_PLAYER)) is not None:
            updates.update(_parse_player_data(player))

        return replace(data, **updates)


def _parse_player_data(player: dict[str, Any]) -> dict[str, Any]:
    """Parse a player event into coordinator fields."""
    track_roles = player.get("trackRoles", {})
    media_data = track_roles.get("mediaData", {})
    metadata = media_data.get("metaData", {})
    active_resource = media_data.get("activeResource", {})
    return {
        "is_playing": player.get("state") == "playing",
        "media_title": track_roles.get("title"),
        "media_artist": metadata.get("artist"),
        "media_album": metadata.get("album"),
        "media_image_url": track_roles.get("icon"),
        "media_service": metadata.get("serviceID"),
        "audio_codec": active_resource.get("codec"),
        "sample_rate": active_resource.get("sampleFrequency"),
        "audio_channels": active_resource.get("nrAudioChannels"),
    }
