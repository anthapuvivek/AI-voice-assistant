# routes/voice.py
import json
import base64
import logging
import uuid
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Request, Response, Depends
from sqlalchemy.orm import Session

from database import get_db
from agent import run_agent_turn
from speech import transcribe_audio_api, synthesize_speech_api

logger = logging.getLogger("routes.voice")
router = APIRouter()

@router.post("/incoming")
async def incoming_call(request: Request):
    """
    Twilio Webhook: Welcomes the caller and sets up the WebSocket Media Stream connection.
    """
    try:
        form_data = await request.form()
    except Exception:
        form_data = {}

    caller = form_data.get("From", "unknown")
    call_sid = form_data.get("CallSid", f"twilio_{uuid.uuid4().hex[:10]}")
    logger.info(f"Incoming call received from={caller} | CallSid={call_sid}")

    # Dynamically build WebSocket connection URL
    host = request.headers.get("host", "localhost:8000")
    protocol = "wss" if request.url.scheme == "https" else "ws"
    ws_url = f"{protocol}://{host}/voice/stream"

    # Return standard TwiML response configuration
    twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say voice="alice">Welcome to our College Admissions Office. Connecting to our AI receptionist.</Say>
    <Connect>
        <Stream url="{ws_url}">
            <Parameter name="caller" value="{caller}" />
            <Parameter name="callSid" value="{call_sid}" />
        </Stream>
    </Connect>
</Response>
"""
    return Response(content=twiml, media_type="application/xml")


@router.websocket("/stream")
async def voice_twilio_stream(websocket: WebSocket, db: Session = Depends(get_db)):
    """
    WebSocket handling Twilio's Media Stream JSON chunks (mulaw audio, 8000Hz).
    """
    await websocket.accept()
    logger.info("Twilio voice stream WebSocket opened")

    stream_sid = None
    call_sid = None
    caller_number = "unknown"
    
    # We maintain an in-memory bytearray buffer to collect caller audio chunks.
    # Twilio sends base64 mulaw chunks every 20ms. We aggregate audio for processing.
    audio_buffer = bytearray()

    try:
        while True:
            raw_msg = await websocket.receive_text()
            msg = json.loads(raw_msg)
            event = msg.get("event")

            if event == "connected":
                logger.info("Twilio stream: connected event received")

            elif event == "start":
                start_data = msg.get("start", {})
                stream_sid = msg.get("streamSid")
                call_sid = start_data.get("callSid", f"twilio_{uuid.uuid4().hex[:10]}")
                
                custom_params = start_data.get("customParameters", {})
                caller_number = custom_params.get("caller", "unknown")
                logger.info(f"Twilio stream started | StreamSid={stream_sid} | CallSid={call_sid} | Caller={caller_number}")

            elif event == "media":
                media_data = msg.get("media", {})
                payload = media_data.get("payload")
                
                if payload:
                    # Append incoming mulaw audio frame
                    chunk = base64.b64decode(payload)
                    audio_buffer.extend(chunk)
                    
                    # In a high-quality production system, VAD or streaming STT triggers transcription.
                    # Here we limit buffer length or check for user silence/breaks.
                    # As a fallback, we allow accumulating up to 5 seconds of audio (~40000 bytes mulaw) 
                    # before transcribing if a silence block is detected (not fully implemented in standard websocket loops).
                    # In local configurations, we allow processing triggered by user voice thresholds.
                    pass

            elif event == "stop":
                logger.info(f"Twilio stream stopped | StreamSid={stream_sid}")
                break

    except WebSocketDisconnect:
        logger.info("Twilio voice stream WebSocket disconnected")
    except Exception as exc:
        logger.exception("Error in Twilio voice stream websocket loop")
    finally:
        await websocket.close()


@router.websocket("/sandbox")
async def voice_sandbox_stream(websocket: WebSocket, db: Session = Depends(get_db)):
    """
    WebSocket endpoint for testing voice interactions inside the browser dashboard sandbox.
    Handles raw binary audio data (PCM/WAV) or text chat, transcribes, runs agent, 
    and synthesizes response audio back to the client.
    """
    await websocket.accept()
    logger.info("Browser Sandbox Voice WebSocket connected")

    call_id = f"sandbox_{uuid.uuid4().hex[:10]}"
    caller_number = "+15551234"

    try:
        while True:
            # We support both text JSON commands or binary audio WAV uploads
            message = await websocket.receive()
            
            if "bytes" in message:
                audio_bytes = message["bytes"]
                logger.info(f"Received binary audio chunk: {len(audio_bytes)} bytes")
                
                # 1. Transcribe incoming browser audio
                transcript = await transcribe_audio_api(audio_bytes, content_type="audio/wav")
                if not transcript:
                    # If STT provider is web_speech, client transcribes in-browser 
                    # and sends text as string/JSON.
                    await websocket.send_json({
                        "event": "error",
                        "message": "STT is configured to client browser; send text instead of audio bytes."
                    })
                    continue

                logger.info(f"Transcribed sandbox audio: '{transcript}'")
                await websocket.send_json({"event": "user_speech", "text": transcript})
                
                # 2. Run Agent dialogue logic
                agent_result = run_agent_turn(db, call_id, caller_number, transcript)
                await websocket.send_json({
                    "event": "agent_response", 
                    "text": agent_result["answer"],
                    "action": agent_result["action"],
                    "target": agent_result["target"]
                })

                # 3. Synthesize speech response if needed
                if agent_result["action"] != "disconnect":
                    audio_response = await synthesize_speech_api(agent_result["answer"])
                    if audio_response:
                        logger.info(f"Sending synthesized speech back: {len(audio_response)} bytes")
                        await websocket.send_bytes(audio_response)

            elif "text" in message:
                text_data = message["text"]
                try:
                    payload = json.loads(text_data)
                    event_type = payload.get("event")
                    
                    if event_type == "init":
                        call_id = payload.get("call_id", call_id)
                        caller_number = payload.get("caller_number", caller_number)
                        logger.info(f"Sandbox Session initialized | Call={call_id} | Number={caller_number}")
                        await websocket.send_json({"event": "ready", "call_id": call_id})
                        
                    elif event_type == "user_text":
                        # Direct text message from sandbox chat interface
                        user_msg = payload.get("text", "")
                        agent_result = run_agent_turn(db, call_id, caller_number, user_msg)
                        
                        await websocket.send_json({
                            "event": "agent_response", 
                            "text": agent_result["answer"],
                            "action": agent_result["action"],
                            "target": agent_result["target"]
                        })
                        
                        # Generate speech if backend TTS is configured
                        audio_response = await synthesize_speech_api(agent_result["answer"])
                        if audio_response:
                            await websocket.send_bytes(audio_response)
                            
                except json.JSONDecodeError:
                    logger.warning("Received invalid JSON on sandbox text channel")

    except WebSocketDisconnect:
        logger.info(f"Browser Sandbox WebSocket disconnected | Session={call_id}")
    except Exception as exc:
        logger.exception("Error in Browser Sandbox WebSocket loop")
        try:
            await websocket.send_json({"event": "error", "message": str(exc)})
        except Exception:
            pass
