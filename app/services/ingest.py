import asyncio
from app.core.config import settings
from app.services import loader
from app.services.chunker import chunk_file

async def ingest_repo(repo_id: str, url: str, store, embedder, jobs: dict) -> None:
    jobs[repo_id] = {"status": "running"}
    try:
        dest = settings.data_dir / repo_id
        await asyncio.to_thread(loader.clone_repo, url, dest)

        def build_chunks():
            out = []
            for path, content in loader.iter_source_files(dest):
                out.extend(chunk_file(path, content,
                                      settings.chunk_max_lines, settings.chunk_overlap))
            return out

        chunks = await asyncio.to_thread(build_chunks)
        vectors = await embedder.embed([c.text for c in chunks])

        await store.delete_repo(repo_id)     # simple full re-index
        await store.upsert(repo_id, chunks, vectors)
        jobs[repo_id] = {"status": "done", "chunks": len(chunks)}
    except Exception as e:
        jobs[repo_id] = {"status": "failed", "error": str(e)}
