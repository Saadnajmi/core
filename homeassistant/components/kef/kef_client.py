"""Async HTTP client for modern KEF speakers."""

from dataclasses import dataclass
import time
from typing import Any

import aiohttp


@dataclass(frozen=True)
class KefSpeakerState:
    """Immutable snapshot of speaker state."""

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


@dataclass(frozen=True)
class KefDspState:
    """DSP and EQ profile state."""

    sound_profile: str | None = None
    profile_name: str | None = None
    dialogue_mode: bool = False
    bass_extension: str | None = None
    wall_mode: bool = False
    desk_mode: bool = False
    sub_out: bool = False
    sub_gain: int = 0
    treble: float = 0.0


@dataclass(frozen=True)
class KefDeviceInfo:
    """Static KEF device information."""

    mac_address: str
    speaker_name: str
    speaker_model: str
    firmware_version: str


class KefApiError(Exception):
    """Base exception for KEF API errors."""


class KefConnectionError(KefApiError):
    """Error connecting to a KEF speaker."""


class KefClient:
    """Async client for modern KEF speakers."""

    def __init__(self, host: str, session: aiohttp.ClientSession) -> None:
        """Initialize the client."""
        self._host = host
        self._session = session
        self._base_url = f"http://{host}"
        self._poll_queue_id: str | None = None
        self._last_poll_time: float = 0

    @property
    def host(self) -> str:
        """Return the speaker host."""
        return self._host

    async def get_data(self, path: str, roles: str = "value") -> list[Any]:
        """Read data from a speaker path."""
        try:
            async with self._session.get(
                f"{self._base_url}/api/getData",
                params={"path": path, "roles": roles},
                timeout=aiohttp.ClientTimeout(total=10),
            ) as response:
                response.raise_for_status()
                data = await response.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError) as err:
            raise KefConnectionError(f"Cannot reach {self._host}: {err}") from err

        if isinstance(data, dict) and "error" in data:
            raise KefApiError(data["error"].get("message", "Unknown error"))
        return data

    async def get_rows(
        self, path: str, start: int = 0, end: int = 100
    ) -> dict[str, Any]:
        """Read rows from a container path."""
        try:
            async with self._session.get(
                f"{self._base_url}/api/getRows",
                params={"path": path, "from": start, "to": end, "roles": "value,title"},
                timeout=aiohttp.ClientTimeout(total=10),
            ) as response:
                response.raise_for_status()
                return await response.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError) as err:
            raise KefConnectionError(f"Cannot reach {self._host}: {err}") from err

    async def set_data(
        self, path: str, value: dict[str, Any], roles: str = "value"
    ) -> Any:
        """Write data to a speaker path."""
        payload = {"path": path, "roles": roles, "value": value}
        try:
            async with self._session.post(
                f"{self._base_url}/api/setData",
                json=payload,
                timeout=aiohttp.ClientTimeout(total=10),
            ) as response:
                response.raise_for_status()
                data = await response.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError) as err:
            raise KefConnectionError(f"Cannot reach {self._host}: {err}") from err

        if isinstance(data, dict) and "error" in data:
            raise KefApiError(data["error"].get("message", "Unknown error"))
        return data

    async def get_device_info(self) -> KefDeviceInfo:
        """Get static device information."""
        mac_data = await self.get_data("settings:/system/primaryMacAddress")
        name_data = await self.get_data("settings:/deviceName")
        firmware_data = await self.get_data("settings:/releasetext")

        firmware = firmware_data[0]["string_"]
        model, separator, version = firmware.partition("_")
        if not separator:
            model = "Unknown"
            version = firmware

        return KefDeviceInfo(
            mac_address=mac_data[0]["string_"],
            speaker_name=name_data[0]["string_"],
            speaker_model=model,
            firmware_version=version,
        )

    async def get_state(self) -> KefSpeakerState:
        """Fetch the complete speaker state."""
        source_data = await self.get_data("settings:/kef/play/physicalSource")
        volume_data = await self.get_data("player:volume")
        mute_data = await self.get_data("settings:/mediaPlayer/mute")
        player_data = await self.get_data("player:player/data")

        player = player_data[0]
        track_roles = player.get("trackRoles", {})
        media_data = track_roles.get("mediaData", {})
        metadata = media_data.get("metaData", {})
        active_resource = media_data.get("activeResource", {})

        return KefSpeakerState(
            source=source_data[0]["kefPhysicalSource"],
            volume=volume_data[0]["i32_"],
            is_muted=mute_data[0]["bool_"],
            is_playing=player.get("state") == "playing",
            media_title=track_roles.get("title"),
            media_artist=metadata.get("artist"),
            media_album=metadata.get("album"),
            media_image_url=track_roles.get("icon"),
            media_service=metadata.get("serviceID"),
            audio_codec=active_resource.get("codec"),
            sample_rate=active_resource.get("sampleFrequency"),
            audio_channels=active_resource.get("nrAudioChannels"),
        )

    async def get_dsp_state(self) -> KefDspState:
        """Read DSP and EQ profile state."""
        rows = await self.get_rows("settings:/kef/dsp/v2", 0, 29)
        values = rows.get("rows", [])

        def _str(index: int) -> str | None:
            if index < len(values) and values[index][0]:
                return values[index][0].get("string_")
            return None

        def _bool(index: int) -> bool:
            if index < len(values) and values[index][0]:
                return values[index][0].get("bool_", False)
            return False

        def _int(index: int) -> int:
            if index < len(values) and values[index][0]:
                return values[index][0].get("i32_", 0)
            return 0

        def _float(index: int) -> float:
            if index < len(values) and values[index][0]:
                return values[index][0].get("double_", 0.0)
            return 0.0

        return KefDspState(
            sound_profile=_str(15),
            profile_name=_str(14),
            dialogue_mode=_bool(5),
            bass_extension=_str(2),
            wall_mode=_bool(25),
            desk_mode=_bool(3),
            sub_out=_bool(20),
            sub_gain=_int(19),
            treble=_float(24),
        )

    async def get_wifi_info(self) -> dict[str, Any]:
        """Get Wi-Fi information."""
        try:
            data = await self.get_data("network:info")
            network_info = data[0].get("networkInfo", {})
            wireless = network_info.get("wireless", {})
            return {
                "ssid": wireless.get("ssid"),
                "signal": wireless.get("signalLevel"),
                "frequency": wireless.get("frequency"),
            }
        except KefApiError, IndexError, KeyError:
            return {}

    async def set_source(self, source: str) -> None:
        """Set the input source."""
        await self.set_data(
            "settings:/kef/play/physicalSource",
            {"type": "kefPhysicalSource", "kefPhysicalSource": source},
        )

    async def power_off(self) -> None:
        """Put the speaker in standby."""
        await self.set_source("standby")

    async def power_on(self) -> None:
        """Power on the speaker."""
        await self.set_data(
            "settings:/kef/play/physicalSource",
            {"type": "kefPhysicalSource", "kefPhysicalSource": "powerOn"},
        )

    async def set_volume(self, volume: int) -> None:
        """Set volume from 0 to 100."""
        await self.set_data(
            "player:volume",
            {"type": "i32_", "i32_": max(0, min(100, volume))},
        )

    async def set_mute(self, muted: bool) -> None:
        """Set the mute state."""
        await self.set_data(
            "settings:/mediaPlayer/mute",
            {"type": "bool_", "bool_": muted},
        )

    async def play_pause(self) -> None:
        """Toggle play and pause."""
        await self.set_data(
            "player:player/control",
            {"control": "pause"},
            roles="activate",
        )

    async def next_track(self) -> None:
        """Skip to the next track."""
        await self.set_data(
            "player:player/control",
            {"control": "next"},
            roles="activate",
        )

    async def previous_track(self) -> None:
        """Skip to the previous track."""
        await self.set_data(
            "player:player/control",
            {"control": "previous"},
            roles="activate",
        )

    async def subscribe_events(self) -> str:
        """Subscribe to speaker events."""
        payload = {
            "subscribe": [
                {"path": "player:volume", "type": "itemWithValue"},
                {"path": "settings:/mediaPlayer/mute", "type": "itemWithValue"},
                {
                    "path": "settings:/kef/play/physicalSource",
                    "type": "itemWithValue",
                },
                {
                    "path": "settings:/kef/host/speakerStatus",
                    "type": "itemWithValue",
                },
                {"path": "player:player/data", "type": "itemWithValue"},
                {"path": "settings:/deviceName", "type": "itemWithValue"},
            ],
            "unsubscribe": [],
        }
        try:
            async with self._session.post(
                f"{self._base_url}/api/event/modifyQueue",
                json=payload,
                timeout=aiohttp.ClientTimeout(total=10),
            ) as response:
                response.raise_for_status()
                raw = await response.text()
        except (aiohttp.ClientError, TimeoutError) as err:
            raise KefConnectionError(f"Cannot subscribe: {err}") from err

        self._poll_queue_id = raw.strip('"')
        self._last_poll_time = time.time()
        return self._poll_queue_id

    async def poll_events(self, timeout: int = 10) -> dict[str, Any]:
        """Long-poll for speaker events."""
        if not self._poll_queue_id or (time.time() - self._last_poll_time) > 50:
            await self.subscribe_events()

        queue_id = self._poll_queue_id
        assert queue_id is not None
        params: dict[str, str | int] = {
            "queueId": queue_id,
            "timeout": timeout,
        }
        try:
            async with self._session.get(
                f"{self._base_url}/api/event/pollQueue",
                params=params,
                timeout=aiohttp.ClientTimeout(total=timeout + 5),
            ) as response:
                response.raise_for_status()
                events = await response.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError) as err:
            self._poll_queue_id = None
            raise KefConnectionError(f"Poll failed: {err}") from err

        self._last_poll_time = time.time()
        parsed: dict[str, Any] = {}
        for event in events:
            path = event.get("path")
            value = event.get("itemValue")
            if path and value is not None:
                parsed[path] = value
        return parsed
