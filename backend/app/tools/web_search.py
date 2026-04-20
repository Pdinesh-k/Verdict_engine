import logging
import httpx
from typing import List, Dict
from ..config import settings

logger = logging.getLogger(__name__)


async def search_web(query: str, max_results: int = 3) -> List[Dict[str, str]]:
    """Search via Tavily (if key present) else DuckDuckGo instant answers."""
    if settings.tavily_api_key:
        return await _tavily_search(query, max_results)
    return await _ddg_search(query, max_results)


async def _tavily_search(query: str, max_results: int) -> List[Dict[str, str]]:
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(
                "https://api.tavily.com/search",
                json={
                    "api_key": settings.tavily_api_key,
                    "query": query,
                    "max_results": max_results,
                    "search_depth": "basic",
                    "include_answer": True,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            results = []
            if data.get("answer"):
                results.append({"title": "Summary", "content": data["answer"], "url": ""})
            for r in data.get("results", [])[:max_results]:
                results.append({
                    "title": r.get("title", ""),
                    "content": r.get("content", "")[:500],
                    "url": r.get("url", ""),
                })
            return results
    except Exception as e:
        logger.warning(f"Tavily search failed: {e}")
        return [{"title": "Search unavailable", "content": "", "url": ""}]


async def _ddg_search(query: str, max_results: int) -> List[Dict[str, str]]:
    """DuckDuckGo instant answer API — no key required."""
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            resp = await client.get(
                "https://api.duckduckgo.com/",
                params={"q": query, "format": "json", "no_html": "1", "skip_disambig": "1"},
            )
            data = resp.json()
            results = []
            if data.get("AbstractText"):
                results.append({
                    "title": data.get("Heading", query),
                    "content": data["AbstractText"][:500],
                    "url": data.get("AbstractURL", ""),
                })
            for topic in data.get("RelatedTopics", [])[:max_results]:
                if isinstance(topic, dict) and topic.get("Text"):
                    results.append({
                        "title": topic.get("Text", "")[:80],
                        "content": topic.get("Text", "")[:400],
                        "url": topic.get("FirstURL", ""),
                    })
            return results or [{"title": "No results", "content": "No web data available.", "url": ""}]
    except Exception as e:
        logger.warning(f"DDG search failed: {e}")
        return [{"title": "Search unavailable", "content": "", "url": ""}]


def format_search_results(results: List[Dict[str, str]]) -> str:
    lines = []
    for i, r in enumerate(results, 1):
        lines.append(f"[{i}] {r['title']}")
        if r["content"]:
            lines.append(f"    {r['content']}")
        if r["url"]:
            lines.append(f"    Source: {r['url']}")
    return "\n".join(lines)
