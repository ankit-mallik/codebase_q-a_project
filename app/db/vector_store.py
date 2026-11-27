import uuid
from qdrant_client import AsyncQdrantClient
from qdrant_client.models import (
    Distance, VectorParams, PointStruct, Filter, FieldCondition,
    MatchValue, FilterSelector, PayloadSchemaType,
)
from app.core.config import settings

class VectorStore:
    def __init__(self, client: AsyncQdrantClient):
        self.client = client
        self.name = settings.collection

    async def ensure_collection(self) -> None:
        if not await self.client.collection_exists(self.name):
            await self.client.create_collection(
                self.name,
                vectors_config=VectorParams(size=settings.embedding_dim,
                                            distance=Distance.COSINE),
            )
            # Index repo_id so per-repo filtering is fast
            await self.client.create_payload_index(
                self.name, field_name="repo_id", field_schema=PayloadSchemaType.KEYWORD
            )

    @staticmethod
    def _repo_filter(repo_id: str) -> Filter:
        return Filter(must=[FieldCondition(key="repo_id", match=MatchValue(value=repo_id))])

    async def delete_repo(self, repo_id: str) -> None:
        await self.client.delete(
            self.name, points_selector=FilterSelector(filter=self._repo_filter(repo_id))
        )

    async def upsert(self, repo_id: str, chunks, vectors) -> None:
        points = [
            PointStruct(
                # Deterministic ID: re-ingesting the same chunk overwrites it
                id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{repo_id}:{c.path}:{c.start_line}")),
                vector=v,
                payload={"repo_id": repo_id, "path": c.path,
                         "start_line": c.start_line, "end_line": c.end_line,
                         "text": c.text},
            )
            for c, v in zip(chunks, vectors)
        ]
        for i in range(0, len(points), 128):
            await self.client.upsert(self.name, points=points[i : i + 128])

    async def search(self, repo_id: str, vector: list[float], limit: int):
        res = await self.client.query_points(
            self.name, query=vector, limit=limit,
            query_filter=self._repo_filter(repo_id), with_payload=True,
        )
        return res.points
