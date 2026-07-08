"""Constants for the Soniox STT Cloud integration."""

import logging

DOMAIN = "soniox_stt_cloud"

_LOGGER = logging.getLogger(__name__)

CONF_PROMPT = "prompt"
CONF_LANGUAGE_HINTS = "language_hints"
CONF_SPEAKER_DIARIZATION = "speaker_diarization"
CONF_ENABLE_ENDPOINT_DETECTION = "enable_endpoint_detection"
CONF_ENDPOINT_LATENCY_LEVEL = "endpoint_latency_level"
CONF_ENDPOINT_SENSITIVITY = "endpoint_sensitivity"
CONF_MAX_ENDPOINT_DELAY_MS = "max_endpoint_delay_ms"

SUPPORTED_LANGUAGES = [
    "af", "ar", "hy", "az", "be", "bs", "bg", "ca", "zh", "cs", "da",
    "nl", "en", "et", "fi", "fr", "gl", "de", "el", "he", "hi", "hu",
    "is", "id", "it", "ja", "kn", "kk", "ko", "lv", "lt", "mk", "ms",
    "mr", "mi", "ne", "no", "fa", "pl", "pt", "ro", "ru", "sr", "sk",
    "sl", "es", "sw", "sv", "tl", "ta", "th", "tr", "uk", "ur", "vi",
    "cy",
]

DEFAULT_PROMPT = ""
DEFAULT_LANGUAGE_HINTS = ["en"]
DEFAULT_SPEAKER_DIARIZATION = True
DEFAULT_ENABLE_ENDPOINT_DETECTION = True
DEFAULT_ENDPOINT_LATENCY_LEVEL = 2
DEFAULT_ENDPOINT_SENSITIVITY = 0.3
DEFAULT_MAX_ENDPOINT_DELAY_MS = 1500
