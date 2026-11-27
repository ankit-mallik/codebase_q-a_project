from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from app.schemas.ingest import IngestRequest
from app.api.deps import get_store, get_embedder
from app.services.ingest import ingest_repo

router = APIRouter(prefix="/repos", tags=["ingest"])

@router.post("", status_code=202)
async def start_ingest(body: IngestRequest, request: Request, bg: BackgroundTasks,
                       store=Depends(get_store), embedder=Depends(get_embedder)):
    bg.add_task(ingest_repo, body.repo_id, str(body.url),
                store, embedder, request.app.state.jobs)
    return {"repo_id": body.repo_id, "status": "queued"}

@router.get("/{repo_id}")
async def ingest_status(repo_id: str, request: Request):
    job = request.app.state.jobs.get(repo_id)
    if not job:
        raise HTTPException(404, "Unknown repo")
    return job
