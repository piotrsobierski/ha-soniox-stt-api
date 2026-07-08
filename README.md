# Soniox STT Cloud API integration for Home Assistant

This HA custom integration lets you use [Soniox](https://soniox.com) cloud speech-to-text for computing speech-to-text in cloud, reducing workload on your Home Assistant server.

Soniox provides two transcription APIs:
- **Real-time** (`stt-rt-v5`) — low-latency WebSocket streaming for live dictation
- **Async** (`stt-async-v5`) — file-based REST API for pre-recorded audio (used by this HA integration)

## Features

- Upload audio from Home Assistant automations/voice pipelines to Soniox for transcription
- Speaker diarization (identify who said what)
- Language hints for better accuracy with mixed-language audio
- Context prompts to improve recognition of domain-specific terms

## Requirements

- A Soniox account → [soniox.com](https://soniox.com)
- An API Key → [Soniox Console](https://console.soniox.com)

## How to install

### HACS

1. Add this repository to your HACS custom repositories:
   ```
   https://github.com/piotrsobierski/ha-soniox-stt-api
   ```
2. Install the `Soniox STT Cloud` integration
3. Restart Home Assistant

### Manual Install

1. Download this repository
2. Copy everything inside the `custom_components` folder into your Home Assistant's `custom_components` folder
3. Restart Home Assistant

## Configuration

Configure via the Home Assistant Dashboard (`Settings → Devices & Services → + Add Integration → Soniox STT Cloud`):

- **API key**: (Required) Your Soniox API key
- **Model**: `stt-async-v5` — file-based async transcription
- **Language hints**: Comma-separated language codes to guide recognition (e.g. `en,pl`)
- **Context prompt**: (Optional) Domain-specific terms to improve accuracy
- **Speaker diarization**: Enable/disable speaker separation in transcripts
- **Endpoint detection**: Enable semantic endpoint detection

## Soniox API

This integration uses the Soniox [async transcription API](https://soniox.com/docs):

1. Audio is uploaded as a WAV file
2. A transcription job is created
3. The job is polled until completion
4. The transcript text is returned to Home Assistant

## Models

| Model | Type | Description |
|-------|------|-------------|
| `stt-async-v5` | Async REST | File-based transcription with full context |
| `stt-rt-v5` | Real-time WebSocket | Low-latency streaming transcription |

## Credits

Based on [ha-openai-whisper-stt-api](https://github.com/fabio-garavini/ha-openai-whisper-stt-api) by fabio-garavini.
