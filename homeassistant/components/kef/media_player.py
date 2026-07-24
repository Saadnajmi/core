"""Media player platform for the KEF integration."""

from typing import Any, override

from homeassistant.components.media_player import (
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import KefConfigEntry
from .const import DEFAULT_SOURCES, MODEL_ALIASES, MODEL_SOURCES
from .coordinator import KefCoordinator
from .entity import KefEntity

PARALLEL_UPDATES = 0

_SUPPORTED_FEATURES = (
    MediaPlayerEntityFeature.VOLUME_SET
    | MediaPlayerEntityFeature.VOLUME_MUTE
    | MediaPlayerEntityFeature.SELECT_SOURCE
    | MediaPlayerEntityFeature.TURN_ON
    | MediaPlayerEntityFeature.TURN_OFF
    | MediaPlayerEntityFeature.PLAY
    | MediaPlayerEntityFeature.PAUSE
    | MediaPlayerEntityFeature.NEXT_TRACK
    | MediaPlayerEntityFeature.PREVIOUS_TRACK
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: KefConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the KEF media player."""
    async_add_entities([KefMediaPlayer(entry.runtime_data.coordinator)])


class KefMediaPlayer(KefEntity, MediaPlayerEntity):
    """Representation of a KEF speaker."""

    _attr_icon = "mdi:speaker-wireless"
    _attr_name = None
    _attr_supported_features = _SUPPORTED_FEATURES

    def __init__(self, coordinator: KefCoordinator) -> None:
        """Initialize the media player."""
        super().__init__(coordinator)
        self._sources = _get_sources_for_model(coordinator.device_info.speaker_model)
        self._attr_source_list = list(self._sources)
        self._attr_unique_id = coordinator.config_entry.unique_id

    @property
    @override
    def state(self) -> MediaPlayerState:
        """Return the state of the speaker."""
        if self.coordinator.data.source == "standby":
            return MediaPlayerState.OFF
        if self.coordinator.data.is_playing:
            return MediaPlayerState.PLAYING
        return MediaPlayerState.ON

    @property
    @override
    def volume_level(self) -> float:
        """Return the volume level."""
        return self.coordinator.data.volume / 100

    @property
    @override
    def is_volume_muted(self) -> bool:
        """Return whether the speaker is muted."""
        return self.coordinator.data.is_muted

    @property
    @override
    def source(self) -> str | None:
        """Return the active source."""
        if self.coordinator.data.source == "standby":
            return None
        reverse_sources = {value: key for key, value in self._sources.items()}
        return reverse_sources.get(
            self.coordinator.data.source, self.coordinator.data.source
        )

    @property
    @override
    def media_title(self) -> str | None:
        """Return the media title."""
        return self.coordinator.data.media_title

    @property
    @override
    def media_artist(self) -> str | None:
        """Return the media artist."""
        return self.coordinator.data.media_artist

    @property
    @override
    def media_album_name(self) -> str | None:
        """Return the media album."""
        return self.coordinator.data.media_album

    @property
    @override
    def media_image_url(self) -> str | None:
        """Return the media image URL."""
        return self.coordinator.data.media_image_url

    @property
    @override
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return read-only DSP attributes."""
        data = self.coordinator.data
        return {
            "sound_profile": data.sound_profile,
            "profile_name": data.profile_name,
            "dialogue_mode": data.dialogue_mode,
            "bass_extension": data.bass_extension,
            "wall_mode": data.wall_mode,
            "desk_mode": data.desk_mode,
            "sub_out": data.sub_out,
            "sub_gain": data.sub_gain,
            "treble": data.treble,
        }

    @override
    async def async_turn_on(self) -> None:
        """Turn on the speaker."""
        await self.coordinator.client.power_on()

    @override
    async def async_turn_off(self) -> None:
        """Turn off the speaker."""
        await self.coordinator.client.power_off()

    @override
    async def async_set_volume_level(self, volume: float) -> None:
        """Set the speaker volume."""
        await self.coordinator.client.set_volume(round(volume * 100))

    @override
    async def async_mute_volume(self, mute: bool) -> None:
        """Set the speaker mute state."""
        await self.coordinator.client.set_mute(mute)

    @override
    async def async_select_source(self, source: str) -> None:
        """Select an input source."""
        await self.coordinator.client.set_source(self._sources[source])

    @override
    async def async_media_play(self) -> None:
        """Start media playback."""
        if not self.coordinator.data.is_playing:
            await self.coordinator.client.play_pause()

    @override
    async def async_media_pause(self) -> None:
        """Pause media playback."""
        if self.coordinator.data.is_playing:
            await self.coordinator.client.play_pause()

    @override
    async def async_media_next_track(self) -> None:
        """Skip to the next track."""
        await self.coordinator.client.next_track()

    @override
    async def async_media_previous_track(self) -> None:
        """Skip to the previous track."""
        await self.coordinator.client.previous_track()


def _get_sources_for_model(model: str) -> dict[str, str]:
    """Return supported sources for a speaker model."""
    return MODEL_SOURCES.get(MODEL_ALIASES.get(model, model), DEFAULT_SOURCES)
