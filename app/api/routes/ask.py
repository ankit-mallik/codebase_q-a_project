from fastapi import APIRouter, Depends
from app.core.config import settings
from app.schemas.ask import AskRequest, AskResponse
from app.api.deps import get_store, get_embedder, get_generator

router = APIRouter(prefix="/ask", tags=["ask"])

@router.post("", response_model=AskResponse)
async def ask(body: AskRequest,
              store=Depends(get_store),
              embedder=Depends(get_embedder),
              generator=Depends(get_generator)):
    [qvec] = await embedder.embed([body.question])
    hits = await store.search(body.repo_id, qvec, settings.top_k)
    return await generator.answer(body.question, hits)
