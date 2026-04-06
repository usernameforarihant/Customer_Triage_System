from triage.agents.llm_factory import embedding_model


async def embed_query(text: str) -> list[float]:
    em = embedding_model()
    return await em.aembed_query(text)


async def embed_documents(texts: list[str]) -> list[list[float]]:
    em = embedding_model()
    return await em.aembed_documents(texts)
