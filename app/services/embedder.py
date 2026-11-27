from openai import AsyncOpenAI
from app.core.config import settings

class Embedder:
    def __init__(self, client: AsyncOpenAI):
        self.client = client

    async def embed(self, texts: list[str], batch_size: int = 32) -> list[list[float]]:
        vectors: list[list[float]] = []
        for i in range(0, len(texts), batch_size):
            resp = await self.client.embeddings.create(
                model=settings.embedding_model,
                input=texts[i : i + batch_size],
            )
            vectors.extend(d.embedding for d in resp.data)
        return vectors
