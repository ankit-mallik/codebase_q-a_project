from contextlib import asynccontextmanager
from fastapi import FastAPI
from openai import AsyncOpenAI
from qdrant_client import AsyncQdrantClient

from app.core.config import settings
from app.db.vector_store import VectorStore
from app.services.embedder import Embedder
from app.services.generator import Generator
from app.api.routes import ingest, ask

@asynccontextmanager
async def lifespan(app: FastAPI):
    embed_client = AsyncOpenAI(base_url=settings.embedding_base_url,
                               api_key=settings.embedding_api_key)
    llm_client = AsyncOpenAI(base_url=settings.llm_base_url,
                             api_key=settings.llm_api_key)
    qdrant = AsyncQdrantClient(url=settings.qdrant_url)

    app.state.store = VectorStore(qdrant)
    app.state.embedder = Embedder(embed_client)
    app.state.generator = Generator(llm_client)
    app.state.jobs = {}

    await app.state.store.ensure_collection()
    yield
    await qdrant.close()

app = FastAPI(title="Codebase Q&A", lifespan=lifespan)
app.include_router(ingest.router)
app.include_router(ask.router)

@app.get("/health")
async def health():
    return {"status": "ok"}
