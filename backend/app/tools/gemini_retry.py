import asyncio
import logging
import re
from typing import Callable, Any

logger = logging.getLogger(__name__)

_RETRYABLE_PHRASES = ("unavailable", "resource_exhausted", "overloaded", "quota", "retry", "high demand", "429", "503", "empty_response")


def _is_retryable(exc: Exception) -> bool:
    msg = str(exc).lower()
    for attr in ("status_code", "code"):
        if getattr(exc, attr, None) in (429, 500, 502, 503, 504):
            return True
    return any(p in msg for p in _RETRYABLE_PHRASES)


def _extract_retry_delay(exc: Exception, default: float = 5.0) -> float:
    msg = str(exc)
    # Gemini 429 errors include: "retryDelay": "14s" or "Please retry in 14.5s"
    for pattern in (r'"retryDelay":\s*"(\d+(?:\.\d+)?)s"', r'retry in (\d+(?:\.\d+)?)s'):
        match = re.search(pattern, msg, re.IGNORECASE)
        if match:
            return float(match.group(1)) + 1.0
    return default


async def gemini_call_with_retry(fn: Callable, *args, max_retries: int = 5, send=None, **kwargs) -> Any:
    for attempt in range(max_retries):
        try:
            result = await fn(*args, **kwargs)
            # Treat empty text response as a soft failure — retry
            if hasattr(result, "text") and not (result.text or "").strip():
                raise RuntimeError("empty_response")
            return result
        except Exception as exc:
            if attempt == max_retries - 1 or not _is_retryable(exc):
                raise
            delay = _extract_retry_delay(exc)
            logger.warning(f"[Gemini retry {attempt+1}/{max_retries}] retrying in {delay:.1f}s — {type(exc).__name__}: {str(exc)[:120]}")
            if send:
                await send("step", {"step": "intent", "message": f"Gemini busy, retrying in {delay:.0f}s... ({attempt+1}/{max_retries})"})
            await asyncio.sleep(delay)
    raise RuntimeError("Max retries exceeded")


async def gemini_stream_with_retry(fn: Callable, *args, max_retries: int = 5, **kwargs):
    for attempt in range(max_retries):
        try:
            stream = await fn(*args, **kwargs)
            async for chunk in stream:
                yield chunk
            return
        except Exception as exc:
            if attempt == max_retries - 1 or not _is_retryable(exc):
                raise
            delay = _extract_retry_delay(exc)
            logger.warning(f"[Gemini stream retry {attempt+1}/{max_retries}] retrying in {delay:.1f}s — {type(exc).__name__}")
            await asyncio.sleep(delay)
    raise RuntimeError("Max retries exceeded")
