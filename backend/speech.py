# speech.py
import logging
import httpx
from typing import Optional

from config import (
    STT_PROVIDER,
    DEEPGRAM_API_KEY,
    TTS_PROVIDER,
    ELEVENLABS_API_KEY,
    OPENAI_API_KEY,
)

logger = logging.getLogger("speech")

# Default voice settings
ELEVENLABS_VOICE_ID = "21m00Tcm4TlvDq8ikWAM"  # Rachel voice
OPENAI_TTS_MODEL = "tts-1"
OPENAI_TTS_VOICE = "alloy"
DEEPGRAM_STT_MODEL = "nova-2"

async def transcribe_audio_api(audio_bytes: bytes, content_type: str = "audio/wav") -> Optional[str]:
    """
    Transcribes audio bytes to text using the configured provider.
    Returns None if provider is 'web_speech' (handled by client) or if transcription fails.
    """
    if STT_PROVIDER == "web_speech":
        logger.info("STT configured as web_speech; skipping backend transcription")
        return None

    if not audio_bytes:
        logger.warning("Empty audio bytes received for transcription")
        return ""

    if STT_PROVIDER == "deepgram":
        if not DEEPGRAM_API_KEY:
            logger.error("Deepgram STT selected but DEEPGRAM_API_KEY is empty")
            return "Error: Missing Deepgram API Key"

        url = f"https://api.deepgram.com/v1/listen?model={DEEPGRAM_STT_MODEL}&smart_format=true"
        headers = {
            "Authorization": f"Token {DEEPGRAM_API_KEY}",
            "Content-Type": content_type,
        }
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(url, content=audio_bytes, headers=headers)
                if response.status_code == 200:
                    data = response.json()
                    transcript = data["results"]["channels"][0]["alternatives"][0]["transcript"]
                    logger.info(f"Deepgram transcription successful: '{transcript}'")
                    return transcript
                else:
                    logger.error(f"Deepgram STT failed with status {response.status_code}: {response.text}")
                    return f"Error: STT failed ({response.status_code})"
        except Exception as exc:
            logger.exception("Exception occurred during Deepgram transcription")
            return f"Error: Deepgram exception ({exc})"

    elif STT_PROVIDER == "openai":
        if not OPENAI_API_KEY:
            logger.error("OpenAI STT selected but OPENAI_API_KEY is empty")
            return "Error: Missing OpenAI API Key"

        url = "https://api.openai.com/v1/audio/transcriptions"
        headers = {
            "Authorization": f"Bearer {OPENAI_API_KEY}",
        }
        files = {
            "file": ("audio.wav", audio_bytes, content_type),
            "model": (None, "whisper-1"),
        }

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(url, headers=headers, files=files)
                if response.status_code == 200:
                    data = response.json()
                    transcript = data["text"]
                    logger.info(f"OpenAI transcription successful: '{transcript}'")
                    return transcript
                else:
                    logger.error(f"OpenAI Whisper failed with status {response.status_code}: {response.text}")
                    return f"Error: Whisper STT failed ({response.status_code})"
        except Exception as exc:
            logger.exception("Exception occurred during OpenAI transcription")
            return f"Error: OpenAI exception ({exc})"

    logger.warning(f"Unknown STT provider configured: {STT_PROVIDER}")
    return None


async def synthesize_speech_api(text: str) -> Optional[bytes]:
    """
    Synthesizes speech audio bytes from text using the configured provider.
    Returns None if provider is 'browser' (synthesis handled by client).
    """
    if TTS_PROVIDER == "browser":
        logger.info("TTS configured as browser; skipping backend speech synthesis")
        return None

    if not text:
        logger.warning("Empty text received for speech synthesis")
        return b""

    if TTS_PROVIDER == "elevenlabs":
        if not ELEVENLABS_API_KEY:
            logger.error("ElevenLabs TTS selected but ELEVENLABS_API_KEY is empty")
            return None

        url = f"https://api.elevenlabs.io/v1/text-to-speech/{ELEVENLABS_VOICE_ID}"
        headers = {
            "xi-api-key": ELEVENLABS_API_KEY,
            "Content-Type": "application/json",
            "accept": "audio/mpeg",
        }
        payload = {
            "text": text,
            "model_id": "eleven_monolingual_v1",
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.75,
            }
        }

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(url, json=payload, headers=headers)
                if response.status_code == 200:
                    logger.info(f"ElevenLabs speech synthesis successful: {len(response.content)} bytes")
                    return response.content
                else:
                    logger.error(f"ElevenLabs TTS failed with status {response.status_code}: {response.text}")
                    return None
        except Exception as exc:
            logger.exception("Exception occurred during ElevenLabs TTS")
            return None

    elif TTS_PROVIDER == "openai":
        if not OPENAI_API_KEY:
            logger.error("OpenAI TTS selected but OPENAI_API_KEY is empty")
            return None

        url = "https://api.openai.com/v1/audio/speech"
        headers = {
            "Authorization": f"Bearer {OPENAI_API_KEY}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": OPENAI_TTS_MODEL,
            "input": text,
            "voice": OPENAI_TTS_VOICE,
        }

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(url, json=payload, headers=headers)
                if response.status_code == 200:
                    logger.info(f"OpenAI TTS successful: {len(response.content)} bytes")
                    return response.content
                else:
                    logger.error(f"OpenAI TTS failed with status {response.status_code}: {response.text}")
                    return None
        except Exception as exc:
            logger.exception("Exception occurred during OpenAI TTS")
            return None

    logger.warning(f"Unknown TTS provider configured: {TTS_PROVIDER}")
    return None
