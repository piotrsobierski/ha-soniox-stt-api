"""Config flow for Soniox STT Cloud integration."""

from __future__ import annotations

import asyncio
from typing import Any

import requests
import voluptuous as vol

from homeassistant import exceptions
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithConfigEntry,
)
from homeassistant.const import (
    CONF_API_KEY,
    CONF_MODEL,
    CONF_NAME,
    CONF_SOURCE,
)
from homeassistant.core import callback
import homeassistant.helpers.config_validation as cv
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .const import (
    _LOGGER,
    CONF_ENABLE_ENDPOINT_DETECTION,
    CONF_ENDPOINT_LATENCY_LEVEL,
    CONF_ENDPOINT_SENSITIVITY,
    CONF_LANGUAGE_HINTS,
    CONF_MAX_ENDPOINT_DELAY_MS,
    CONF_PROMPT,
    CONF_SPEAKER_DIARIZATION,
    DEFAULT_ENABLE_ENDPOINT_DETECTION,
    DEFAULT_ENDPOINT_LATENCY_LEVEL,
    DEFAULT_ENDPOINT_SENSITIVITY,
    DEFAULT_LANGUAGE_HINTS,
    DEFAULT_MAX_ENDPOINT_DELAY_MS,
    DEFAULT_PROMPT,
    DEFAULT_SPEAKER_DIARIZATION,
    DOMAIN,
    SUPPORTED_LANGUAGES,
)
from .soniox_provider import SonioxModel, soniox_providers


async def validate_api_key(api_key: str):
    """Validate the Soniox API key by hitting the models endpoint.

    Soniox doesn't expose a full OpenAI-compatible /v1/models endpoint, so we
    check the key by fetching account info or the transcription models list.
    """
    obscured = api_key
    _LOGGER.debug("Validating Soniox API key")

    try:
        response = await asyncio.to_thread(
            requests.get,
            url=f"https://api.soniox.com/v1/models",
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=10,
        )
    except requests.exceptions.RequestException as e:
        _LOGGER.error("Soniox API validation connection error: %s", e)
        raise ConnectionError from e

    _LOGGER.debug(
        "Soniox validation returned %d - %s",
        response.status_code,
        response.reason,
    )

    if response.status_code == 401:
        raise InvalidAPIKey

    if response.status_code != 200:
        _LOGGER.warning(
            "Soniox API validation returned %d: %s",
            response.status_code,
            response.text[:200],
        )
        # Non-200 but not 401 — the API might still work for STT.
        # Don't block setup.

    _LOGGER.debug("Soniox API key validation successful")
    return True


class OptionsFlowHandler(OptionsFlowWithConfigEntry):
    """Handle Soniox STT Cloud options."""

    config_entry: ConfigEntry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the Soniox options."""

        errors = {}
        if user_input is not None:
            return self.async_create_entry(
                title=self.config_entry.title,
                data={
                    CONF_MODEL: user_input[CONF_MODEL],
                    CONF_LANGUAGE_HINTS: user_input.get(CONF_LANGUAGE_HINTS, DEFAULT_LANGUAGE_HINTS),
                    CONF_PROMPT: user_input.get(CONF_PROMPT, DEFAULT_PROMPT),
                    CONF_SPEAKER_DIARIZATION: user_input.get(CONF_SPEAKER_DIARIZATION, DEFAULT_SPEAKER_DIARIZATION),
                    CONF_ENABLE_ENDPOINT_DETECTION: user_input.get(CONF_ENABLE_ENDPOINT_DETECTION, DEFAULT_ENABLE_ENDPOINT_DETECTION),
                    CONF_ENDPOINT_LATENCY_LEVEL: user_input.get(CONF_ENDPOINT_LATENCY_LEVEL, DEFAULT_ENDPOINT_LATENCY_LEVEL),
                    CONF_ENDPOINT_SENSITIVITY: user_input.get(CONF_ENDPOINT_SENSITIVITY, DEFAULT_ENDPOINT_SENSITIVITY),
                    CONF_MAX_ENDPOINT_DELAY_MS: user_input.get(CONF_MAX_ENDPOINT_DELAY_MS, DEFAULT_MAX_ENDPOINT_DELAY_MS),
                },
            )

        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                data_schema=vol.Schema(
                    {
                        vol.Required(CONF_MODEL): vol.In(
                            [x.name for x in soniox_providers[
                                self.config_entry.data[CONF_SOURCE]
                            ].models]
                        ),
                        vol.Optional(CONF_LANGUAGE_HINTS): cv.string,
                        vol.Optional(CONF_PROMPT): cv.string,
                        vol.Optional(
                            CONF_SPEAKER_DIARIZATION,
                            default=DEFAULT_SPEAKER_DIARIZATION,
                        ): cv.boolean,
                        vol.Optional(
                            CONF_ENABLE_ENDPOINT_DETECTION,
                            default=DEFAULT_ENABLE_ENDPOINT_DETECTION,
                        ): cv.boolean,
                        vol.Optional(
                            CONF_ENDPOINT_SENSITIVITY,
                            default=DEFAULT_ENDPOINT_SENSITIVITY,
                        ): vol.All(vol.Coerce(float), vol.Range(min=-1.0, max=1.0)),
                        vol.Optional(
                            CONF_ENDPOINT_LATENCY_LEVEL,
                            default=DEFAULT_ENDPOINT_LATENCY_LEVEL,
                        ): vol.All(vol.Coerce(int), vol.Range(min=0, max=3)),
                        vol.Optional(
                            CONF_MAX_ENDPOINT_DELAY_MS,
                            default=DEFAULT_MAX_ENDPOINT_DELAY_MS,
                        ): vol.All(vol.Coerce(int), vol.Range(min=500, max=3000)),
                    }
                ),
                suggested_values={
                    CONF_MODEL: soniox_providers[self.config_entry.data[CONF_SOURCE]]
                    .models[self.config_entry.options[CONF_MODEL]]
                    .name,
                    CONF_LANGUAGE_HINTS: self.config_entry.options.get(CONF_LANGUAGE_HINTS, DEFAULT_LANGUAGE_HINTS),
                    CONF_PROMPT: self.config_entry.options.get(CONF_PROMPT, DEFAULT_PROMPT),
                    CONF_SPEAKER_DIARIZATION: self.config_entry.options.get(
                        CONF_SPEAKER_DIARIZATION, DEFAULT_SPEAKER_DIARIZATION
                    ),
                    CONF_ENABLE_ENDPOINT_DETECTION: self.config_entry.options.get(
                        CONF_ENABLE_ENDPOINT_DETECTION, DEFAULT_ENABLE_ENDPOINT_DETECTION
                    ),
                    CONF_ENDPOINT_LATENCY_LEVEL: self.config_entry.options.get(
                        CONF_ENDPOINT_LATENCY_LEVEL, DEFAULT_ENDPOINT_LATENCY_LEVEL
                    ),
                    CONF_ENDPOINT_SENSITIVITY: self.config_entry.options.get(
                        CONF_ENDPOINT_SENSITIVITY, DEFAULT_ENDPOINT_SENSITIVITY
                    ),
                    CONF_MAX_ENDPOINT_DELAY_MS: self.config_entry.options.get(
                        CONF_MAX_ENDPOINT_DELAY_MS, DEFAULT_MAX_ENDPOINT_DELAY_MS
                    ),
                },
            ),
            errors=errors,
        )


class ConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle UI config flow."""

    VERSION = 1
    MINOR_VERSION = 1

    _provider_index: int | None = None

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: ConfigEntry,
    ) -> OptionsFlowHandler:
        """Options callback."""
        return OptionsFlowHandler(config_entry)

    async def async_step_user(
        self,
        user_input: dict[str, Any] | None = None,
        errors: dict[str, str] | None = None,
    ) -> ConfigFlowResult:
        """Handle initial step."""
        errors = {}
        if user_input is not None:
            self._provider_index = 0  # Only Soniox for now
            return await self.async_step_soniox()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_SOURCE, default="0"): SelectSelector(
                        SelectSelectorConfig(
                            options=[
                                SelectOptionDict(value=str(i), label=p.name)
                                for i, p in enumerate(soniox_providers)
                            ],
                            mode=SelectSelectorMode.DROPDOWN,
                        )
                    ),
                }
            ),
            errors=errors,
        )

    async def async_step_soniox(
        self,
        user_input: dict[str, Any] | None = None,
        errors: dict[str, str] | None = None,
    ) -> ConfigFlowResult:
        """Handle the Soniox configuration step."""
        errors = {}

        provider = soniox_providers[self._provider_index]

        if user_input is not None:
            try:
                await validate_api_key(user_input[CONF_API_KEY])

                return self.async_create_entry(
                    title=user_input.get(CONF_NAME),
                    data={
                        CONF_SOURCE: self._provider_index,
                        CONF_NAME: user_input[CONF_NAME],
                        CONF_API_KEY: user_input[CONF_API_KEY],
                    },
                    options={
                        CONF_MODEL: [x.name for x in provider.models].index(
                            user_input[CONF_MODEL]
                        ),
                        CONF_LANGUAGE_HINTS: user_input.get(
                            CONF_LANGUAGE_HINTS, DEFAULT_LANGUAGE_HINTS
                        ),
                        CONF_PROMPT: user_input.get(CONF_PROMPT, DEFAULT_PROMPT),
                        CONF_SPEAKER_DIARIZATION: user_input.get(
                            CONF_SPEAKER_DIARIZATION, DEFAULT_SPEAKER_DIARIZATION
                        ),
                        CONF_ENABLE_ENDPOINT_DETECTION: user_input.get(
                            CONF_ENABLE_ENDPOINT_DETECTION, DEFAULT_ENABLE_ENDPOINT_DETECTION
                        ),
                    },
                )

            except requests.exceptions.RequestException as e:
                _LOGGER.error(e)
                errors["base"] = "connection_error"
            except InvalidAPIKey:
                errors[CONF_API_KEY] = "invalid_api_key"
            except ConnectionError:
                errors["base"] = "connection_error"

        return self.async_show_form(
            step_id="soniox",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_NAME, default=f"{provider.name} STT"
                    ): cv.string,
                    vol.Required(CONF_API_KEY): cv.string,
                    vol.Required(
                        CONF_MODEL,
                        default=provider.models[provider.default_model].name,
                    ): vol.In([x.name for x in provider.models]),
                    vol.Optional(
                        CONF_LANGUAGE_HINTS, default=",".join(DEFAULT_LANGUAGE_HINTS)
                    ): cv.string,
                    vol.Optional(CONF_PROMPT): cv.string,
                    vol.Optional(
                        CONF_SPEAKER_DIARIZATION,
                        default=DEFAULT_SPEAKER_DIARIZATION,
                    ): cv.boolean,
                    vol.Optional(
                        CONF_ENABLE_ENDPOINT_DETECTION,
                        default=DEFAULT_ENABLE_ENDPOINT_DETECTION,
                    ): cv.boolean,
                }
            ),
            errors=errors,
        )

    async def async_step_reconfigure(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Config Flow reconfiguration."""
        errors = {}

        entry = self.hass.config_entries.async_get_entry(self.context["entry_id"])
        provider = soniox_providers[entry.data.get(CONF_SOURCE, 0)]
        model = provider.models[entry.options.get(CONF_MODEL, provider.default_model)]

        if user_input is not None:
            api_key = user_input.get(CONF_API_KEY, entry.data.get(CONF_API_KEY, ""))
            if api_key:
                try:
                    await validate_api_key(api_key)
                except InvalidAPIKey:
                    errors[CONF_API_KEY] = "invalid_api_key"
                except ConnectionError:
                    errors["base"] = "connection_error"

            if not errors:
                self.hass.config_entries.async_update_entry(
                    entry=entry,
                    title=user_input[CONF_NAME],
                    data={
                        CONF_SOURCE: entry.data.get(CONF_SOURCE, 0),
                        CONF_NAME: user_input[CONF_NAME],
                        CONF_API_KEY: api_key,
                    },
                    options={
                        CONF_MODEL: [x.name for x in provider.models].index(
                            user_input[CONF_MODEL]
                        ),
                        CONF_LANGUAGE_HINTS: user_input.get(CONF_LANGUAGE_HINTS, DEFAULT_LANGUAGE_HINTS),
                        CONF_PROMPT: user_input.get(CONF_PROMPT, DEFAULT_PROMPT),
                        CONF_SPEAKER_DIARIZATION: user_input.get(
                            CONF_SPEAKER_DIARIZATION, DEFAULT_SPEAKER_DIARIZATION
                        ),
                        CONF_ENABLE_ENDPOINT_DETECTION: user_input.get(
                            CONF_ENABLE_ENDPOINT_DETECTION, DEFAULT_ENABLE_ENDPOINT_DETECTION
                        ),
                    },
                )
                await self.hass.config_entries.async_reload(self.context["entry_id"])
                return self.async_abort(reason="reconfigure_successful")

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                data_schema=vol.Schema(
                    {
                        vol.Required(
                            CONF_NAME, default=f"{provider.name} STT"
                        ): cv.string,
                        vol.Optional(CONF_API_KEY): cv.string,
                        vol.Required(
                            CONF_MODEL,
                            default=provider.models[provider.default_model].name,
                        ): vol.In([x.name for x in provider.models]),
                        vol.Optional(
                            CONF_LANGUAGE_HINTS, default="en"
                        ): cv.string,
                        vol.Optional(CONF_PROMPT): cv.string,
                        vol.Optional(
                            CONF_SPEAKER_DIARIZATION,
                            default=DEFAULT_SPEAKER_DIARIZATION,
                        ): cv.boolean,
                        vol.Optional(
                            CONF_ENABLE_ENDPOINT_DETECTION,
                            default=DEFAULT_ENABLE_ENDPOINT_DETECTION,
                        ): cv.boolean,
                    }
                ),
                suggested_values={
                    CONF_NAME: entry.data.get(CONF_NAME),
                    CONF_API_KEY: "",
                    CONF_MODEL: model.name,
                    CONF_LANGUAGE_HINTS: entry.options.get(CONF_LANGUAGE_HINTS, DEFAULT_LANGUAGE_HINTS),
                    CONF_PROMPT: entry.options.get(CONF_PROMPT),
                    CONF_SPEAKER_DIARIZATION: entry.options.get(
                        CONF_SPEAKER_DIARIZATION, DEFAULT_SPEAKER_DIARIZATION
                    ),
                    CONF_ENABLE_ENDPOINT_DETECTION: entry.options.get(
                        CONF_ENABLE_ENDPOINT_DETECTION, DEFAULT_ENABLE_ENDPOINT_DETECTION
                    ),
                },
            ),
            errors=errors,
        )


class InvalidAPIKey(exceptions.HomeAssistantError):
    """Invalid api_key error."""