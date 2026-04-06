from fastapi import APIRouter

from triage.api.v1 import feedback, search, tickets

api_router = APIRouter(prefix="/v1")
api_router.include_router(tickets.router, prefix="/tickets", tags=["tickets"])
api_router.include_router(search.router, tags=["search"])
api_router.include_router(feedback.router, tags=["feedback"])
