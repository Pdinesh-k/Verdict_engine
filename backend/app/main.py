import asyncio
import json
import logging
import uuid
from typing import Dict, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from .agents.graph import run_intent, run_analysis
from .models.schemas import FormField

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s — %(message)s")
logger = logging.getLogger(__name__)

# In-memory session store: session_id → intent data waiting for form submit
_sessions: Dict[str, Dict[str, Any]] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Adversarial Decision Engine starting up...")
    yield
    logger.info("Shutting down.")


app = FastAPI(
    title="Adversarial Decision Engine",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "adversarial-decision-engine"}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    session_id = str(uuid.uuid4())
    logger.info(f"WS connected: {session_id}")

    async def send(event_type: str, payload: Dict[str, Any]):
        """Stream a message to the connected frontend client."""
        try:
            await websocket.send_text(json.dumps({"type": event_type, "payload": payload}))
        except Exception as e:
            logger.warning(f"WS send error: {e}")

    await send("connected", {"session_id": session_id})

    try:
        while True:
            raw = await websocket.receive_text()
            msg = json.loads(raw)
            msg_type = msg.get("type")
            payload = msg.get("payload", {})

            # ── Phase 1: User sends their query ──────────────────────────
            if msg_type == "query":
                query = payload.get("query", "").strip()
                if not query:
                    await send("error", {"message": "Query cannot be empty."})
                    continue

                _sessions[session_id] = {"query": query}

                try:
                    intent, web_context = await run_intent(query, send)
                    _sessions[session_id].update({
                        "intent_domain": intent.domain,
                        "intent_summary": intent.summary,
                        "intent_fields": intent.fields,
                        "web_context": web_context,
                    })
                except Exception as e:
                    logger.error(f"Intent error: {e}")
                    await send("error", {"message": str(e)})

            # ── Phase 2: User submits the dynamic form ───────────────────
            elif msg_type == "form_submit":
                session = _sessions.get(session_id)
                if not session or "intent_fields" not in session:
                    await send("error", {"message": "No active session. Send a query first."})
                    continue

                user_inputs = payload.get("inputs", {})

                async def _run():
                    try:
                        await run_analysis(
                            query=session["query"],
                            session_id=session_id,
                            intent_domain=session["intent_domain"],
                            intent_summary=session["intent_summary"],
                            intent_fields=session["intent_fields"],
                            web_context=session.get("web_context", ""),
                            user_inputs=user_inputs,
                            send=send,
                        )
                        await send("complete", {"session_id": session_id})
                    except Exception as e:
                        logger.error(f"Analysis error: {e}", exc_info=True)
                        await send("error", {"message": str(e)})

                asyncio.create_task(_run())

            # ── Reset ─────────────────────────────────────────────────────
            elif msg_type == "reset":
                _sessions.pop(session_id, None)
                session_id = str(uuid.uuid4())
                _sessions[session_id] = {}
                await send("connected", {"session_id": session_id})

            else:
                await send("error", {"message": f"Unknown message type: {msg_type}"})

    except WebSocketDisconnect:
        logger.info(f"WS disconnected: {session_id}")
        _sessions.pop(session_id, None)
    except Exception as e:
        logger.error(f"WS error: {e}", exc_info=True)
        _sessions.pop(session_id, None)
