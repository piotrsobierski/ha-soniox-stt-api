"""Soniox API speech-to-text entity.

Uses the Soniox async (file) REST API: uploads audio as a file, creates a
transcription job, and polls until complete. This matches the Home Assistant
SpeechToTextEntity pattern which receives a complete audio stream.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterable
import io
import time
import wave

import requests

from homeassistant.components.stt import (
    AudioBitRates,
    AudioChannels,
    AudioCodecs,
    AudioFormats,
    AudioSampleRates,
    SpeechMetadata,
    SpeechResult,
    SpeechResultState,
    SpeechToTextEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    CONF_API_KEY,
    CONF_MODEL,
    CONF_NAME,
    CONF_SOURCE,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import _LOGGER
from .const import (
    CONF_LANGUAGE_HINTS,
    CONF_PROMPT,
    CONF_SPEAKER_DIARIZATION,
    SUPPORTED_LANGUAGES,
)
from .soniox_provider import SonioxModel, soniox_providers

API_BASE = "https://api.soniox.com/v1"
ASYNC_MODEL = "stt-async-v5"
POLL_INTERVAL = 2.0
MAX_POLL_TIME = 600


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Soniox speech platform via config entry."""
    _LOGGER.debug("STT setup Entry %s", config_entry.entry_id)

    provider = soniox_providers[config_entry.data[CONF_SOURCE]]
    model = provider.models[config_entry.options[CONF_MODEL]]

    async_add_entities([
        SonioxSTTCloudEntity(
            api_key=config_entry.data[CONF_API_KEY],
            model=model,
            language_hints=config_entry.options.get(CONF_LANGUAGE_HINTS, "en"),
            prompt=config_entry.options.get(CONF_PROMPT, ""),
            speaker_diarization=config_entry.options.get(
                CONF_SPEAKER_DIARIZATION, True
            ),
            name=config_entry.data[CONF_NAME],
            unique_id=config_entry.entry_id,
        )
    ])


class SonioxSTTCloudEntity(SpeechToTextEntity):
    """Soniox STT API provider entity."""

    def __init__(
        self,
        api_key: str,
        model: SonioxModel,
        language_hints: str,
        prompt: str,
        speaker_diarization: bool,
        name: str,
        unique_id: str,
    ) -> None:
        """Init STT service."""
        self.api_key = api_key
        self.model = model
        self.language_hints = [h.strip() for h in language_hints.split(",") if h.strip()]
        self.prompt = prompt
        self.speaker_diarization = speaker_diarization
        self._attr_name = name
        self._attr_unique_id = unique_id

    @property
    def supported_languages(self) -> list[str]:
        """Return a list of supported languages."""
        return SUPPORTED_LANGUAGES

    @property
    def supported_formats(self) -> list[AudioFormats]:
        """Return a list of supported formats."""
        return [AudioFormats.WAV]

    @property
    def supported_codecs(self) -> list[AudioCodecs]:
        """Return a list of supported codecs."""
        return [AudioCodecs.PCM]

    @property
    def supported_bit_rates(self) -> list[AudioBitRates]:
        """Return a list of supported bit rates."""
        return [
            AudioBitRates.BITRATE_8,
            AudioBitRates.BITRATE_16,
            AudioBitRates.BITRATE_24,
            AudioBitRates.BITRATE_32,
        ]

    @property
    def supported_sample_rates(self) -> list[AudioSampleRates]:
        """Return a list of supported sample rates."""
        return [
            AudioSampleRates.SAMPLERATE_8000,
            AudioSampleRates.SAMPLERATE_16000,
            AudioSampleRates.SAMPLERATE_44100,
            AudioSampleRates.SAMPLERATE_48000,
        ]

    @property
    def supported_channels(self) -> list[AudioChannels]:
        """Return a list of supported channels."""
        return [AudioChannels.CHANNEL_MONO, AudioChannels.CHANNEL_STEREO]

    async def async_process_audio_stream(
        self, metadata: SpeechMetadata, stream: AsyncIterable[bytes]
    ) -> SpeechResult:
        """Process an audio stream to STT service.

        Uses the Soniox async transcription pipeline:
          1. Write incoming PCM chunks to a WAV file in memory
          2. Upload the file to Soniox -> file_id
          3. Create a transcription job -> transcription_id
          4. Poll until completed
          5. Fetch the transcript tokens
          6. Delete the file and job server-side
          7. Return the concatenated text
        """
        _LOGGER.debug("Processing audio stream: %s", metadata)

        data = b""
        async for chunk in stream:
            data += chunk

        if not data:
            _LOGGER.error("No audio data received")
            return SpeechResult("", SpeechResultState.ERROR)

        try:
            # Build the WAV buffer from raw PCM
            temp_file = io.BytesIO()
            with wave.open(temp_file, "wb") as wav_file:
                wav_file.setnchannels(metadata.channel)
                wav_file.setframerate(metadata.sample_rate)
                wav_file.setsampwidth(2)
                wav_file.writeframes(data)

            temp_file.seek(0)
            _LOGGER.debug(
                "WAV audio buffer created: %.2f MB",
                temp_file.getbuffer().nbytes / (1024 * 1024),
            )

            # Step 1: Upload file
            _LOGGER.debug("Uploading audio to Soniox...")
            upload_resp = await asyncio.to_thread(
                requests.post,
                f"{API_BASE}/files",
                headers={"Authorization": f"Bearer {self.api_key}"},
                files={"file": ("audio.wav", temp_file, "audio/wav")},
                timeout=300,
            )
            upload_resp.raise_for_status()
            file_id = upload_resp.json()["id"]
            _LOGGER.debug("Soniox upload successful, file_id=%s", file_id)

            # Step 2: Create transcription
            transcription_body = {
                "file_id": file_id,
                "model": ASYNC_MODEL,
                "enable_speaker_diarization": self.speaker_diarization,
                "language_hints": self.language_hints,
            }
            if self.prompt:
                transcription_body["context"] = self.prompt

            _LOGGER.debug("Creating Soniox transcription...")
            transcribe_resp = await asyncio.to_thread(
                requests.post,
                f"{API_BASE}/transcriptions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json=transcription_body,
                timeout=60,
            )
            transcribe_resp.raise_for_status()
            transcription_id = transcribe_resp.json()["id"]
            _LOGGER.debug("Soniox transcription created, id=%s", transcription_id)

            # Step 3: Poll until complete
            _LOGGER.debug("Polling Soniox transcription %s...", transcription_id)
            status = None
            start_time = time.time()

            while True:
                if time.time() - start_time > MAX_POLL_TIME:
                    _LOGGER.error("Soniox transcription timed out after %ds", MAX_POLL_TIME)
                    # Clean up
                    await asyncio.to_thread(
                        requests.delete,
                        f"{API_BASE}/transcriptions/{transcription_id}",
                        headers={"Authorization": f"Bearer {self.api_key}"},
                        timeout=30,
                    )
                    await asyncio.to_thread(
                        requests.delete,
                        f"{API_BASE}/files/{file_id}",
                        headers={"Authorization": f"Bearer {self.api_key}"},
                        timeout=30,
                    )
                    return SpeechResult("", SpeechResultState.ERROR)

                status_resp = await asyncio.to_thread(
                    requests.get,
                    f"{API_BASE}/transcriptions/{transcription_id}",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    timeout=60,
                )
                status_resp.raise_for_status()
                info = status_resp.json()
                status = info.get("status")

                if status == "completed":
                    _LOGGER.debug("Soniox transcription completed")
                    break
                if status == "error":
                    error_msg = info.get("error_message", "Unknown error")
                    _LOGGER.error("Soniox transcription error: %s", error_msg)
                    return SpeechResult("", SpeechResultState.ERROR)

                await asyncio.sleep(POLL_INTERVAL)

            # Step 4: Fetch transcript tokens
            transcript_resp = await asyncio.to_thread(
                requests.get,
                f"{API_BASE}/transcriptions/{transcription_id}/transcript",
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=120,
            )
            transcript_resp.raise_for_status()
            tokens = transcript_resp.json().get("tokens", [])

            # Build the full transcript text from tokens
            # Soniox tokens include speaker tags; for a pure text result
            # we concatenate the text fields
            full_text = "".join(t.get("text", "") for t in tokens)
            # Remove Soniox boundary sentinels
            full_text = full_text.replace("<end>", "").replace("<fin>", "").strip()

            _LOGGER.debug("TRANSCRIPTION: %s", full_text[:200])

            # Step 5: Clean up server-side resources (best-effort)
            await asyncio.to_thread(
                requests.delete,
                f"{API_BASE}/transcriptions/{transcription_id}",
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=30,
            )
            await asyncio.to_thread(
                requests.delete,
                f"{API_BASE}/files/{file_id}",
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=30,
            )

            if not full_text:
                _LOGGER.error("Empty transcription result")
                return SpeechResult("", SpeechResultState.ERROR)

            return SpeechResult(full_text, SpeechResultState.SUCCESS)

        except requests.exceptions.RequestException as e:
            _LOGGER.error("Soniox API request failed: %s", e)
            return SpeechResult("", SpeechResultState.ERROR)
        except Exception as e:
            _LOGGER.error("Soniox transcription failed: %s", e, exc_info=True)
            return SpeechResult("", SpeechResultState.ERROR)