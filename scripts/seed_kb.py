"""Ingest markdown/txt from data/kb into Postgres (requires OPENAI_API_KEY for embeddings).

Usage (repo root):
  set DATABASE_URL=postgresql+asyncpg://...
  set OPENAI_API_KEY=...
  python scripts/seed_kb.py
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "apps" / "api" / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from triage.db.session import async_session_factory
from triage.retrieval.ingest import ingest_directory


async def main() -> None:
    kb = ROOT / "data" / "kb"
    async with async_session_factory() as session:
        n = await ingest_directory(session, kb)
        await session.commit()
        print(f"Ingested chunks: {n} from {kb}")


if __name__ == "__main__":
    asyncio.run(main())
