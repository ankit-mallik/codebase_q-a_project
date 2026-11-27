import asyncio, json
from pathlib import Path
from openai import AsyncOpenAI
from qdrant_client import AsyncQdrantClient
from app.core.config import settings
from app.db.vector_store import VectorStore
from app.services.embedder import Embedder

REPO_ID = "demo"
K = settings.top_k

async def main():
    store = VectorStore(AsyncQdrantClient(url=settings.qdrant_url))
    embedder = Embedder(AsyncOpenAI(base_url=settings.embedding_base_url,
                                    api_key=settings.embedding_api_key))
    rows = [json.loads(l) for l in Path("eval/questions.jsonl").read_text().splitlines() if l.strip()]
    hits_at_k, rr_sum = 0, 0.0
    for row in rows:
        [qvec] = await embedder.embed([row["question"]])
        paths = [p.payload["path"] for p in await store.search(REPO_ID, qvec, K)]
        if row["expected_path"] in paths:
            hits_at_k += 1
            rr_sum += 1 / (paths.index(row["expected_path"]) + 1)
    print(f"Hit rate@{K}: {hits_at_k / len(rows):.2f}")
    print(f"MRR:        {rr_sum / len(rows):.2f}")

asyncio.run(main())
