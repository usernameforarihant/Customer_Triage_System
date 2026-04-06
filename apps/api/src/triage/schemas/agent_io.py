from pydantic import BaseModel, Field


class ClassifierOutput(BaseModel):
    category: str = Field(description="Support category label")
    confidence: float = Field(ge=0.0, le=1.0)
    rationale_short: str = ""
    needs_human_review: bool = False


class PriorityOutput(BaseModel):
    priority: str = Field(description="One of P0, P1, P2, P3")
    reason_codes: list[str] = Field(default_factory=list)
    sla_minutes: int | None = None
    escalate: bool = False


class EntityExtractorOutput(BaseModel):
    order_id: str | None = None
    product: str | None = None
    amount: float | None = None
    currency: str | None = None


class RouterOutput(BaseModel):
    team: str
    queue: str = "default"
    tags: list[str] = Field(default_factory=list)
    suggested_override: str | None = None
    override_confidence: float | None = None


class RetrievedChunk(BaseModel):
    id: str
    source_doc: str
    text: str
    score: float | None = None


class Citation(BaseModel):
    chunk_id: str
    excerpt: str


class ResponseOutput(BaseModel):
    customer_reply: str
    internal_notes: str = ""
    citations: list[Citation] = Field(default_factory=list)
    next_actions: list[str] = Field(default_factory=list)
