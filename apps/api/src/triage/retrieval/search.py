from __future__ import annotations

import hashlib

from sqlalchemy.ext.asyncio import AsyncSession

from triage.core.config import get_settings
from triage.core.redis_client import cache_get_json, cache_set_json
from triage.db import repo
from triage.retrieval import embed
from triage.schemas.agent_io import RetrievedChunk


def _cache_key(prefix: str, q: str) -> str:
    h = hashlib.sha256(q.encode("utf-8")).hexdigest()
    return f"{prefix}:{h}"


async def search_knowledge(session: AsyncSession, query: str) -> list[RetrievedChunk]:
    s = get_settings()
    key = _cache_key("rag", query)
    cached = await cache_get_json(key)
    if isinstance(cached, list):
        return [RetrievedChunk.model_validate(x) for x in cached]

    embedding = await embed.embed_query(query)
    rows = await repo.vector_search_chunks(session, embedding, s.rag_top_k)
    chunks = [
        RetrievedChunk(
            id=str(r.id),
            source_doc=r.source_doc,
            text=r.text[:4000],
            score=None,
        )
        for r in rows
    ]
    await cache_set_json(key, [c.model_dump() for c in chunks])
    return chunks
