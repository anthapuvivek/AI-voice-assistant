# tests/test_speech.py
import pytest
from unittest.mock import AsyncMock, patch

from speech import transcribe_audio_api, synthesize_speech_api

@pytest.mark.asyncio
async def test_speech_fallbacks():
    # Test that default web_speech/browser fallbacks immediately return None
    # since transcription and synthesis are offloaded to client browser.
    with patch("speech.STT_PROVIDER", "web_speech"):
        res = await transcribe_audio_api(b"dummy_bytes")
        assert res is None

    with patch("speech.TTS_PROVIDER", "browser"):
        res = await synthesize_speech_api("Hello")
        assert res is None


@pytest.mark.asyncio
async def test_speech_api_missing_keys():
    # Test Deepgram returns error/fails gracefully if API key is missing
    with patch("speech.STT_PROVIDER", "deepgram"), patch("speech.DEEPGRAM_API_KEY", ""):
        res = await transcribe_audio_api(b"dummy_bytes")
        assert "Missing Deepgram API Key" in res

    # Test ElevenLabs returns None if key is missing
    with patch("speech.TTS_PROVIDER", "elevenlabs"), patch("speech.ELEVENLABS_API_KEY", ""):
        res = await synthesize_speech_api("Hello")
        assert res is None
