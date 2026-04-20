import logging
import hashlib
from typing import List, Dict

try:
    from qdrant_client import AsyncQdrantClient
    from qdrant_client.models import (
        Distance, VectorParams, PointStruct, Filter,
        FieldCondition, MatchValue,
    )
    QDRANT_AVAILABLE = True
except ImportError:
    QDRANT_AVAILABLE = False

try:
    from sentence_transformers import SentenceTransformer
    ST_AVAILABLE = True
except ImportError:
    ST_AVAILABLE = False

from ..config import settings

logger = logging.getLogger(__name__)

COLLECTION = "debate_memory"
VECTOR_DIM = 384  # all-MiniLM-L6-v2

_embedder = None
_client = None


def _get_embedder():
    global _embedder
    if not ST_AVAILABLE:
        return None
    if _embedder is None:
        _embedder = SentenceTransformer("all-MiniLM-L6-v2")
    return _embedder


async def get_client():
    global _client
    if not QDRANT_AVAILABLE:
        return None
    if _client is None:
        _client = AsyncQdrantClient(host=settings.qdrant_host, port=settings.qdrant_port)
        await _ensure_collection(_client)
    return _client


async def _ensure_collection(client):
    try:
        collections = await client.get_collections()
        names = [c.name for c in collections.collections]
        if COLLECTION not in names:
            await client.create_collection(
                collection_name=COLLECTION,
                vectors_config=VectorParams(size=VECTOR_DIM, distance=Distance.COSINE),
            )
            logger.info(f"Created Qdrant collection: {COLLECTION}")
    except Exception as e:
        logger.warning(f"Qdrant collection setup failed (vector memory disabled): {e}")


async def store_search_result(session_id: str, content: str, metadata: Dict):
    if not QDRANT_AVAILABLE or not ST_AVAILABLE:
        return
    try:
        client = await get_client()
        if client is None:
            return
        embedder = _get_embedder()
        vector = embedder.encode(content).tolist()
        point_id = int(hashlib.md5(f"{session_id}{content}".encode()).hexdigest(), 16) % (2**63)
        await client.upsert(
            collection_name=COLLECTION,
            points=[PointStruct(id=point_id, vector=vector, payload={"session_id": session_id, "content": content, **metadata})],
        )
    except Exception as e:
        logger.warning(f"Vector store error (non-fatal): {e}")


async def retrieve_similar(session_id: str, query: str, top_k: int = 3) -> List[Dict]:
    if not QDRANT_AVAILABLE or not ST_AVAILABLE:
        return []
    try:
        client = await get_client()
        if client is None:
            return []
        embedder = _get_embedder()
        vector = embedder.encode(query).tolist()
        results = await client.search(
            collection_name=COLLECTION,
            query_vector=vector,
            query_filter=Filter(
                must=[FieldCondition(key="session_id", match=MatchValue(value=session_id))]
            ),
            limit=top_k,
        )
        return [{"content": r.payload.get("content", ""), "score": r.score} for r in results]
    except Exception as e:
        logger.warning(f"Vector retrieval error (non-fatal): {e}")
        return []
