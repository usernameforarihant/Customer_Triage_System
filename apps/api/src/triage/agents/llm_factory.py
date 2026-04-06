from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from triage.core.config import get_settings


def triage_llm(*, for_response: bool = False) -> ChatOpenAI:
    s = get_settings()
    model = s.llm_model_response if for_response else s.llm_model_triage
    kw: dict = {"model": model, "temperature": 0, "api_key": s.openai_api_key or "unused"}
    if s.openai_base_url:
        kw["base_url"] = s.openai_base_url
    return ChatOpenAI(**kw)


def embedding_model() -> OpenAIEmbeddings:
    s = get_settings()
    kw: dict = {"model": s.embedding_model, "api_key": s.openai_api_key or "unused"}
    if s.openai_base_url:
        kw["base_url"] = s.openai_base_url
    return OpenAIEmbeddings(**kw)


def llm_enabled() -> bool:
    s = get_settings()
    return bool(s.openai_api_key) and s.triage_use_llm
