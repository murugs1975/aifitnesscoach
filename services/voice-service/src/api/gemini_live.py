"""
Voice Service - Gemini Live API WebSocket Proxy

Provides a WebSocket endpoint that proxies audio between the client
and Google's Gemini Multimodal Live API for real-time voice coaching.

Architecture:
  Client <-> Our WebSocket <-> Gemini Live API

The backend injects coaching context (user profile, health data, goals)
as a system instruction and defines function calling tools so Gemini
can fetch live data from our services mid-conversation.

Client protocol:
  Binary messages: raw PCM audio (16-bit, 16kHz, mono)
  JSON text messages:
    {"type": "text", "text": "..."} — send text to Gemini
    {"type": "control", "action": "stop"} — end session

Server sends to client:
  Binary: raw PCM audio from Gemini (24kHz)
  JSON text:
    {"type": "status", ...}         — connection status updates
    {"type": "transcript", ...}     — input/output transcriptions
    {"type": "tool_call", ...}      — tool call notifications
    {"type": "interrupted"}         — user interrupted Gemini
    {"type": "turn_complete"}       — Gemini finished a turn
    {"type": "error", ...}          — errors
"""

import asyncio
import json
import logging
import os
import uuid

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

import httpx

from config.settings import dynamic_settings

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Gemini Live"])

# Internal service URLs
USER_SERVICE_URL = os.getenv("USER_SERVICE_URL", "http://user-service:8001")
HEALTH_SERVICE_URL = os.getenv("HEALTH_SERVICE_URL", "http://health-service:8002")
COACHING_SERVICE_URL = os.getenv("COACHING_SERVICE_URL", "http://coaching-service:8003")
KNOWLEDGE_SERVICE_URL = os.getenv("KNOWLEDGE_SERVICE_URL", "http://knowledge-service:8008")
ML_SERVICE_URL = os.getenv("ML_PREDICTION_SERVICE_URL", "http://ml-prediction-service:8006")


# ---------------------------------------------------------------------------
# Helpers: fetch user context at session start
# ---------------------------------------------------------------------------

async def _fetch_user_profile(user_id: str, token: str) -> dict:
    """Fetch user profile from user-service for coaching context."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(
                f"{USER_SERVICE_URL}/users/{user_id}",
                headers={"Authorization": f"Bearer {token}"},
            )
            if resp.status_code == 200:
                return resp.json()
    except Exception as exc:
        logger.warning("Failed to fetch user profile for %s: %s", user_id, exc)
    return {}


async def _fetch_health_summary(user_id: str, token: str) -> dict:
    """Fetch recent health summary from health-service."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(
                f"{HEALTH_SERVICE_URL}/health/{user_id}/summary",
                headers={"Authorization": f"Bearer {token}"},
            )
            if resp.status_code == 200:
                return resp.json()
    except Exception as exc:
        logger.warning("Failed to fetch health summary for %s: %s", user_id, exc)
    return {}


# ---------------------------------------------------------------------------
# Build Gemini session configuration
# ---------------------------------------------------------------------------

def _build_system_instruction(profile: dict, health: dict) -> str:
    """Build a coaching system instruction from user context."""
    parts = [
        "You are an AI Fitness Coach providing personalized health and fitness guidance.",
        "Respond naturally in a conversational tone. Be encouraging and supportive.",
        "Keep responses concise since this is a voice conversation.",
        "You have access to tools for the user's health data, workout and nutrition plans, "
        "fitness goals, ML-based predictions (fatigue, injury risk, readiness), and a "
        "knowledge base of exercise science and nutrition information. Use these tools "
        "to provide personalized, evidence-based advice rather than generic responses.",
    ]

    if profile:
        name = profile.get("display_name", "")
        level = profile.get("fitness_level", "")
        goals = profile.get("fitness_goals") or []
        conditions = profile.get("medical_conditions") or []
        injuries = profile.get("injuries") or []
        restrictions = profile.get("dietary_restrictions") or []

        if name:
            parts.append(f"\nUser's name: {name}")
        if level:
            parts.append(f"Fitness level: {level}")
        if goals:
            parts.append(f"Fitness goals: {', '.join(goals)}")
        if conditions:
            parts.append(
                f"IMPORTANT - Medical conditions: {', '.join(conditions)}. "
                "Always consider these when giving advice."
            )
        if injuries:
            parts.append(
                f"IMPORTANT - Injuries: {', '.join(injuries)}. "
                "Never suggest exercises that could aggravate these."
            )
        if restrictions:
            parts.append(f"Dietary restrictions: {', '.join(restrictions)}")

    if health:
        summary_str = json.dumps(health, default=str)[:500]
        parts.append(f"\nRecent health data snapshot: {summary_str}")

    parts.extend([
        "\nSAFETY RULES:",
        "- Never provide medical diagnoses or replace professional medical advice.",
        "- If the user reports pain, dizziness, or concerning symptoms, advise consulting a healthcare professional.",
        "- Always consider the user's medical conditions and injuries.",
        "- Recommend appropriate intensity based on fitness level.",
    ])

    return "\n".join(parts)


def _build_tools() -> list:
    """Build function-calling tool declarations for Gemini."""
    return [
        {
            "function_declarations": [
                {
                    "name": "get_health_metrics",
                    "description": (
                        "Get the user's recent health metrics from their "
                        "connected fitness device (steps, calories, heart rate, "
                        "sleep, weight, active minutes)"
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "metric_type": {
                                "type": "string",
                                "description": "Type of health metric to retrieve",
                                "enum": [
                                    "steps", "calories", "heart_rate",
                                    "sleep", "weight", "active_minutes",
                                ],
                            },
                            "days": {
                                "type": "integer",
                                "description": "Number of days to look back (default 7, max 30)",
                            },
                        },
                        "required": ["metric_type"],
                    },
                },
                {
                    "name": "get_health_summary",
                    "description": "Get an aggregated health summary for the user (daily overview)",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "period": {
                                "type": "string",
                                "description": "Aggregation period",
                                "enum": ["daily", "weekly", "monthly"],
                            },
                        },
                    },
                },
                {
                    "name": "search_knowledge_base",
                    "description": (
                        "Search the fitness and nutrition knowledge base for "
                        "evidence-based information, exercise techniques, "
                        "nutrition guidelines, or recovery protocols"
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "The search query for the knowledge base",
                            },
                            "category": {
                                "type": "string",
                                "description": "Optional category to filter results",
                                "enum": [
                                    "exercise", "nutrition", "recovery",
                                    "mental_health", "general",
                                ],
                            },
                        },
                        "required": ["query"],
                    },
                },
                {
                    "name": "get_workout_plan",
                    "description": (
                        "Get the user's current workout plan including exercises, "
                        "sets, reps, and schedule"
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {},
                    },
                },
                {
                    "name": "get_nutrition_plan",
                    "description": (
                        "Get the user's current nutrition plan including meal "
                        "suggestions, macros, and dietary guidelines"
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {},
                    },
                },
                {
                    "name": "get_user_goals",
                    "description": (
                        "Get the user's fitness goals, targets, and current "
                        "progress towards those goals"
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {},
                    },
                },
                {
                    "name": "get_ml_predictions",
                    "description": (
                        "Get ML-based health and fitness predictions for the user "
                        "including fatigue level, injury risk, workout readiness, "
                        "recovery time, and more"
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "prediction_type": {
                                "type": "string",
                                "description": (
                                    "Type of prediction to retrieve. "
                                    "Use 'all' for a complete overview."
                                ),
                                "enum": [
                                    "all", "fatigue", "injury_risk",
                                    "readiness", "recovery", "sleep_quality",
                                    "calorie_balance", "weight_trend",
                                    "workout_adherence", "goal_progress",
                                ],
                            },
                        },
                        "required": ["prediction_type"],
                    },
                },
            ]
        }
    ]


# ---------------------------------------------------------------------------
# Handle Gemini tool calls by querying our internal services
# ---------------------------------------------------------------------------

async def _handle_tool_call(tool_call, user_id: str, token: str) -> list:
    """Execute Gemini function calls against our internal services."""
    # Import types lazily to avoid import errors when google-genai not installed
    from google.genai import types

    function_responses = []

    for fc in tool_call.function_calls:
        result = {"error": "Unknown function"}
        args = fc.args or {}

        try:
            if fc.name == "get_health_metrics":
                metric_type = args.get("metric_type", "steps")
                days = min(args.get("days", 7), 30)
                async with httpx.AsyncClient(timeout=10.0) as client:
                    resp = await client.get(
                        f"{HEALTH_SERVICE_URL}/health/{user_id}/metrics",
                        params={"metric_type": metric_type, "days": str(days)},
                        headers={"Authorization": f"Bearer {token}"},
                    )
                    result = resp.json() if resp.status_code == 200 else {
                        "message": f"No {metric_type} data available"
                    }

            elif fc.name == "get_health_summary":
                period = args.get("period", "daily")
                async with httpx.AsyncClient(timeout=10.0) as client:
                    resp = await client.get(
                        f"{HEALTH_SERVICE_URL}/health/{user_id}/summary",
                        params={"period": period},
                        headers={"Authorization": f"Bearer {token}"},
                    )
                    result = resp.json() if resp.status_code == 200 else {
                        "message": "No health summary available"
                    }

            elif fc.name == "search_knowledge_base":
                query = args.get("query", "")
                category = args.get("category")
                payload = {"query": query, "top_k": 3}
                if category:
                    payload["categories"] = [category]
                async with httpx.AsyncClient(timeout=10.0) as client:
                    resp = await client.post(
                        f"{KNOWLEDGE_SERVICE_URL}/api/v1/knowledge/context",
                        json=payload,
                    )
                    if resp.status_code == 200:
                        data = resp.json()
                        result = {
                            "context": (data.get("context_text", "") or "")[:1500],
                            "sources": [
                                s.get("document_title", "Unknown")
                                for s in (data.get("sources", []) or [])[:3]
                            ],
                            "total_results": data.get("total_chunks", 0),
                        }
                    else:
                        result = {"message": "No relevant knowledge found"}

            elif fc.name == "get_workout_plan":
                async with httpx.AsyncClient(timeout=10.0) as client:
                    resp = await client.get(
                        f"{COACHING_SERVICE_URL}/coaching/{user_id}/plan",
                        headers={"Authorization": f"Bearer {token}"},
                    )
                    result = resp.json() if resp.status_code == 200 else {
                        "message": "No workout plan available"
                    }

            elif fc.name == "get_nutrition_plan":
                async with httpx.AsyncClient(timeout=10.0) as client:
                    resp = await client.get(
                        f"{COACHING_SERVICE_URL}/coaching/{user_id}/nutrition",
                        headers={"Authorization": f"Bearer {token}"},
                    )
                    result = resp.json() if resp.status_code == 200 else {
                        "message": "No nutrition plan available"
                    }

            elif fc.name == "get_user_goals":
                async with httpx.AsyncClient(timeout=10.0) as client:
                    resp = await client.get(
                        f"{COACHING_SERVICE_URL}/coaching/{user_id}/goals",
                        headers={"Authorization": f"Bearer {token}"},
                    )
                    result = resp.json() if resp.status_code == 200 else {
                        "message": "No goals data available"
                    }

            elif fc.name == "get_ml_predictions":
                prediction_type = args.get("prediction_type", "all")
                endpoint = (
                    f"{ML_SERVICE_URL}/predict/{user_id}/all"
                    if prediction_type == "all"
                    else f"{ML_SERVICE_URL}/predict/{user_id}/{prediction_type}"
                )
                async with httpx.AsyncClient(timeout=15.0) as client:
                    resp = await client.get(
                        endpoint,
                        headers={"Authorization": f"Bearer {token}"},
                    )
                    result = resp.json() if resp.status_code == 200 else {
                        "message": f"No {prediction_type} prediction available"
                    }

        except Exception as exc:
            logger.error("Tool call error for %s: %s", fc.name, exc)
            result = {"error": f"Failed to fetch data: {exc}"}

        # Truncate large results to avoid exceeding Gemini context
        result_str = json.dumps(result, default=str)[:2000]
        function_responses.append(
            types.FunctionResponse(
                id=fc.id,
                name=fc.name,
                response={"result": result_str},
            )
        )

    return function_responses


# ---------------------------------------------------------------------------
# Main WebSocket endpoint
# ---------------------------------------------------------------------------

@router.websocket("/voice/gemini-live")
async def gemini_live_stream(websocket: WebSocket):
    """
    WebSocket proxy between the browser client and Google Gemini Live API.

    Query parameters:
        token:   Firebase auth token for service-to-service calls.
        user_id: User identifier for personalisation.
    """
    token = websocket.query_params.get("token", "")
    user_id = websocket.query_params.get("user_id", "")

    await websocket.accept()
    session_id = f"gl_{uuid.uuid4().hex[:12]}"

    logger.info("Gemini Live connected: session=%s user=%s", session_id, user_id)

    await websocket.send_json({
        "type": "status",
        "status": "initializing",
        "session_id": session_id,
        "message": "Setting up Gemini Live session...",
    })

    try:
        # ------------------------------------------------------------------
        # 1. Load platform settings for voice_ai
        # ------------------------------------------------------------------
        voice_cfg = await dynamic_settings.get_voice_ai_config()

        if voice_cfg.get("enabled", "true").lower() != "true":
            await websocket.send_json({
                "type": "error",
                "code": "DISABLED",
                "message": "Gemini Live voice mode is disabled in platform settings",
            })
            await websocket.close()
            return

        model_name = voice_cfg.get(
            "gemini_live_model",
            "gemini-2.5-flash-native-audio-preview-12-2025",
        )
        api_key = voice_cfg.get("gemini_api_key", "")

        # Fall back to LLM category's Gemini key
        if not api_key:
            llm_cfg = await dynamic_settings.get_llm_config()
            api_key = llm_cfg.get("gemini_api_key", "")

        # Final fallback: env var
        if not api_key:
            api_key = os.getenv("GEMINI_API_KEY", "")

        if not api_key:
            await websocket.send_json({
                "type": "error",
                "code": "NO_API_KEY",
                "message": "Gemini API key not configured. Set it in Platform Settings > Voice AI or LLM.",
            })
            await websocket.close()
            return

        # ------------------------------------------------------------------
        # 2. Fetch user context for system instruction
        # ------------------------------------------------------------------
        profile_task = _fetch_user_profile(user_id, token) if user_id else asyncio.sleep(0, result={})
        health_task = _fetch_health_summary(user_id, token) if user_id else asyncio.sleep(0, result={})
        user_profile, health_summary = await asyncio.gather(profile_task, health_task)

        system_instruction = _build_system_instruction(
            user_profile or {}, health_summary or {}
        )
        tools = _build_tools()

        # ------------------------------------------------------------------
        # 3. Connect to Gemini Live API
        # ------------------------------------------------------------------
        # Lazy import to avoid hard failure if google-genai not installed
        from google import genai
        from google.genai import types

        gemini_client = genai.Client(api_key=api_key)

        gemini_config = {
            "response_modalities": ["AUDIO"],
            "system_instruction": system_instruction,
            "tools": tools,
            "speech_config": {
                "voice_config": {
                    "prebuilt_voice_config": {"voice_name": "Kore"},
                },
            },
            "input_audio_transcription": {},
            "output_audio_transcription": {},
        }

        async with gemini_client.aio.live.connect(
            model=model_name, config=gemini_config
        ) as gemini_session:
            await websocket.send_json({
                "type": "status",
                "status": "connected",
                "session_id": session_id,
                "message": "Gemini Live session active",
            })

            # --------------------------------------------------------------
            # Background task: Gemini -> Client
            # --------------------------------------------------------------
            async def _forward_gemini_to_client():
                try:
                    while True:
                        turn = gemini_session.receive()
                        async for response in turn:
                            # Audio data
                            if response.data is not None:
                                await websocket.send_bytes(response.data)

                            # Tool calls
                            if response.tool_call:
                                fn_names = [
                                    fc.name for fc in response.tool_call.function_calls
                                ]
                                logger.info("Tool call: %s", fn_names)
                                await websocket.send_json({
                                    "type": "tool_call",
                                    "functions": fn_names,
                                })
                                fn_responses = await _handle_tool_call(
                                    response.tool_call, user_id, token
                                )
                                await gemini_session.send_tool_response(
                                    function_responses=fn_responses
                                )

                            # Server content events
                            if response.server_content:
                                sc = response.server_content

                                if getattr(sc, "interrupted", False):
                                    await websocket.send_json({"type": "interrupted"})

                                ot = getattr(sc, "output_transcription", None)
                                if ot and getattr(ot, "text", None):
                                    await websocket.send_json({
                                        "type": "transcript",
                                        "text": ot.text,
                                        "source": "output",
                                    })

                                it = getattr(sc, "input_transcription", None)
                                if it and getattr(it, "text", None):
                                    await websocket.send_json({
                                        "type": "transcript",
                                        "text": it.text,
                                        "source": "input",
                                    })

                                if getattr(sc, "turn_complete", False):
                                    await websocket.send_json({"type": "turn_complete"})

                except asyncio.CancelledError:
                    pass
                except Exception as exc:
                    logger.error("Gemini->Client error: %s", exc)
                    try:
                        await websocket.send_json({
                            "type": "error",
                            "code": "GEMINI_ERROR",
                            "message": str(exc),
                        })
                    except Exception:
                        pass

            gemini_task = asyncio.create_task(_forward_gemini_to_client())

            # --------------------------------------------------------------
            # Main loop: Client -> Gemini
            # --------------------------------------------------------------
            try:
                while True:
                    message = await websocket.receive()

                    if "bytes" in message:
                        # Raw PCM audio from client mic -> Gemini
                        await gemini_session.send_realtime_input(
                            audio=types.Blob(
                                data=message["bytes"],
                                mime_type="audio/pcm;rate=16000",
                            )
                        )

                    elif "text" in message:
                        data = json.loads(message["text"])

                        if data.get("type") == "text":
                            await gemini_session.send_client_content(
                                turns={"parts": [{"text": data["text"]}]},
                                turn_complete=True,
                            )

                        elif data.get("type") == "control":
                            if data.get("action") == "stop":
                                break

            except WebSocketDisconnect:
                logger.info("Gemini Live client disconnected: session=%s", session_id)
            finally:
                gemini_task.cancel()
                try:
                    await gemini_task
                except asyncio.CancelledError:
                    pass

    except WebSocketDisconnect:
        logger.info("Gemini Live disconnected during setup: session=%s", session_id)
    except Exception as exc:
        logger.error("Gemini Live error: session=%s error=%s", session_id, exc)
        try:
            await websocket.send_json({
                "type": "error",
                "code": "SESSION_ERROR",
                "message": str(exc),
            })
        except Exception:
            pass
