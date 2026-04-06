from fastapi import Header, HTTPException

from triage.core.config import get_settings


async def verify_api_key(x_api_key: str | None = Header(default=None)) -> None:
    if not x_api_key or x_api_key not in get_settings().api_key_set:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
