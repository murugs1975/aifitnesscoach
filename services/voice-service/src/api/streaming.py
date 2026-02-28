"""
Voice Service - WebSocket Streaming Endpoint

Provides real-time bidirectional voice streaming: audio frames are sent
by the client, transcribed via STT, forwarded to the chat service for
AI responses, and synthesized back to audio via TTS.

Protocol:
  - Binary messages: raw audio frames from the client.
  - JSON text messages: control commands from the client.
    - {"type": "end_of_speech", "language_code": "en-US"} triggers processing.
    - {"type": "control", "action": "pause|resume|stop"} for session control.
    - {"type": "config", ...} to update session configuration.

Server sends:
  - JSON: transcription results, AI responses, status/error messages.
  - Binary: synthesized audio bytes for the AI response.
"""

import json
import logging
import uuid
from datetime import datetime

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from src.services.chat_client import chat_client
from src.services.speech_to_text import stt_service
from src.services.text_to_speech import tts_service

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Streaming"])


@router.websocket("/voice/stream")
async def stream_voice(websocket: WebSocket):
    """
    WebSocket endpoint for real-time voice streaming.

    Full loop: audio in -> STT -> chat-service -> TTS -> audio out.

    Query parameters:
        token: Authentication bearer token.
        user_id: User identifier for the chat service.
    """
    # Extract auth info from query parameters (WebSocket cannot use headers)
    token = websocket.query_params.get("token")
    user_id = websocket.query_params.get("user_id")

    await websocket.accept()

    session_id = f"session_{uuid.uuid4().hex[:12]}"
    logger.info("WebSocket connected: session_id=%s user_id=%s", session_id, user_id)

    # Send connection confirmation
    await websocket.send_json(
        {
            "type": "status",
            "status": "connected",
            "session_id": session_id,
            "message": "Voice streaming session established",
        }
    )

    audio_buffer = bytearray()
    conversation_id = None

    try:
        while True:
            message = await websocket.receive()

            if "bytes" in message:
                # Accumulate audio frames
                audio_data = message["bytes"]
                audio_buffer.extend(audio_data)

                # Send interim transcription acknowledgment
                await websocket.send_json(
                    {
                        "type": "transcription",
                        "is_final": False,
                        "transcript": "processing...",
                        "confidence": 0.0,
                        "timestamp": datetime.utcnow().isoformat() + "Z",
                    }
                )

            elif "text" in message:
                data = json.loads(message["text"])

                if data.get("type") == "end_of_speech":
                    # Process the accumulated audio buffer
                    if audio_buffer:
                        language_code = data.get("language_code", "en-US")

                        # 1. Transcribe accumulated audio
                        result = await stt_service.transcribe(
                            bytes(audio_buffer),
                            language_code=language_code,
                        )
                        transcript = result.get("transcript", "")

                        # Send final transcription to client
                        await websocket.send_json(
                            {
                                "type": "transcription",
                                "is_final": True,
                                "transcript": transcript,
                                "confidence": result.get("confidence", 0),
                                "timestamp": datetime.utcnow().isoformat() + "Z",
                            }
                        )

                        # 2. Forward to chat service for AI response
                        if transcript and user_id:
                            chat_response = await chat_client.send_message(
                                user_id, transcript, conversation_id, token
                            )
                            ai_text = chat_response.get("message", {}).get(
                                "content", ""
                            )
                            conversation_id = chat_response.get("conversation_id")

                            # Send AI text response to client
                            await websocket.send_json(
                                {
                                    "type": "ai_response",
                                    "text": ai_text,
                                    "conversation_id": conversation_id,
                                }
                            )

                            # 3. Synthesize AI response to audio and send
                            if ai_text:
                                audio_bytes, _, _ = await tts_service.synthesize(
                                    text=ai_text
                                )
                                await websocket.send_bytes(audio_bytes)

                        audio_buffer.clear()

                elif data.get("type") == "control":
                    action = data.get("action")
                    logger.info(
                        "Control message: action=%s session_id=%s",
                        action,
                        session_id,
                    )
                    await websocket.send_json(
                        {
                            "type": "status",
                            "status": action,
                            "message": f"Action '{action}' acknowledged",
                        }
                    )

                elif data.get("type") == "config":
                    # Accept configuration updates for the session
                    logger.info(
                        "Config update: session_id=%s config=%s",
                        session_id,
                        data,
                    )
                    await websocket.send_json(
                        {
                            "type": "status",
                            "status": "configured",
                            "message": "Session configuration updated",
                        }
                    )

                elif data.get("type") == "synthesize":
                    # Direct synthesis request within streaming context
                    text = data.get("text", "")
                    if text:
                        audio_bytes, _, _ = await tts_service.synthesize(text=text)
                        await websocket.send_bytes(audio_bytes)

    except WebSocketDisconnect:
        logger.info("WebSocket disconnected: session_id=%s", session_id)
    except Exception as e:
        logger.error(
            "WebSocket error: session_id=%s error=%s", session_id, str(e)
        )
        try:
            await websocket.send_json(
                {
                    "type": "error",
                    "code": "STREAM_ERROR",
                    "message": str(e),
                }
            )
        except Exception:
            pass
