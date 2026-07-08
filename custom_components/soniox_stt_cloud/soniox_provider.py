"""Soniox STT API Providers."""

from .const import SUPPORTED_LANGUAGES


class SonioxModel:
    """Soniox Model."""

    def __init__(self, name: str, rest_model: str | None = None, languages: list | None = None) -> None:
        """Init."""
        self.name = name
        self.rest_model = rest_model or name
        self.languages = languages or SUPPORTED_LANGUAGES


class SonioxProvider:
    """Soniox API Provider."""

    def __init__(self, name: str, url: str, ws_url: str, models: list[SonioxModel], default_model: int) -> None:
        """Init."""
        self.name = name
        self.url = url
        self.ws_url = ws_url
        self.models = models
        self.default_model = default_model


soniox_providers = [
    SonioxProvider(
        "Soniox",
        "https://api.soniox.com/v1",
        "wss://stt-rt.soniox.com/transcribe-websocket",
        [
            SonioxModel("stt-rt-v5", rest_model=None),        # real-time WebSocket model
            SonioxModel("stt-async-v5", rest_model="stt-async-v5"),  # async (file) REST model
        ],
        0
    ),
]