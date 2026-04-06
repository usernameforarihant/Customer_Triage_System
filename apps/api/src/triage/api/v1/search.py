from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from triage.core.security import verify_api_key
from triage.db.session import get_db
from triage.retrieval.search import search_knowledge

router = APIRouter(dependencies=[Depends(verify_api_key)])


class SearchBody(BaseModel):
    query: str = Field(min_length=1, max_length=10_000)


@router.post("/search", response_model=list[dict])
async def search(body: SearchBody, session: AsyncSession = Depends(get_db)) -> list[dict]:
    chunks = await search_knowledge(session, body.query)
    return [c.model_dump() for c in chunks]
