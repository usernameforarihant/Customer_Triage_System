from __future__ import annotations

import uuid
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from triage.db.models import KnowledgeChunk
from triage.retrieval import embed


def _chunk_text(text: str, max_chars: int = 1200) -> list[str]:
    text = text.strip()
    if not text:
        return []
    parts: list[str] = []
    start = 0
    while start < len(text):
        parts.append(text[start : start + max_chars])
        start += max_chars
    return parts


async def ingest_text_chunks(
    session: AsyncSession,
    source_doc: str,
    full_text: str,
    metadata: dict | None = None,
) -> int:
    chunks = _chunk_text(full_text)
    if not chunks:
        return 0
    vectors = await embed.embed_documents(chunks)
    count = 0
    for text, vector in zip(chunks, vectors, strict=True):
        session.add(
            KnowledgeChunk(
                id=uuid.uuid4(),
                source_doc=source_doc,
                text=text,
                metadata_=metadata or {},
                embedding=vector,
            )
        )
        count += 1
    await session.flush()
    return count


async def ingest_directory(session: AsyncSession, directory: Path) -> int:
    total = 0
    for path in sorted(directory.glob("**/*")):
        if path.is_file() and path.suffix.lower() in {".md", ".txt"}:
            text = path.read_text(encoding="utf-8", errors="replace")
            total += await ingest_text_chunks(
                session, source_doc=str(path.name), full_text=text, metadata={"path": str(path)}
            )
    return total
