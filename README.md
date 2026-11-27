# Codebase Q&A

Codebase Q&A lets you index a Git repository and ask natural-language questions about it. Answers include citations with file paths and line ranges.

Everything runs locally. [Ollama](https://ollama.com) provides the chat and embedding models, [Qdrant](https://qdrant.tech) stores the code vectors, and [FastAPI](https://fastapi.tiangolo.com) serves the API and a small web UI.

## Features

- Clones a public HTTPS Git repository and indexes its source files
- Splits code into overlapping line-based chunks that keep their line ranges
- Embeds chunks with a local embedding model and stores them in Qdrant
- Answers questions using retrieved code only, with `[n]` citations
- Background ingestion with status polling
- Web UI at `/` and interactive API docs at `/docs`
- Retrieval evaluation script (hit rate@k and MRR)

## Architecture

```
Ingest:  Git repo -> filter files -> chunk -> embed (Ollama) -> store (Qdrant)
Ask:     question -> embed (Ollama) -> search (Qdrant) -> prompt LLM (Ollama) -> answer + citations
```

## Project structure

```
codebase-qa/
├── app/
│   ├── main.py                 # App factory, lifespan, routes, static files
│   ├── api/
│   │   ├── deps.py             # Dependency getters for shared services
│   │   └── routes/
│   │       ├── ingest.py       # POST /repos, GET /repos/{repo_id}
│   │       └── ask.py          # POST /ask
│   ├── core/
│   │   └── config.py           # Settings loaded from environment / .env
│   ├── db/
│   │   └── vector_store.py     # Qdrant wrapper (create, upsert, search, delete)
│   ├── schemas/
│   │   ├── ingest.py           # IngestRequest
│   │   └── ask.py              # AskRequest, Citation, AskResponse
│   ├── services/
│   │   ├── loader.py           # Git clone and file filtering
│   │   ├── chunker.py          # Line-based chunking
│   │   ├── embedder.py         # Batched embeddings
│   │   ├── generator.py        # Prompt building and LLM answers
│   │   └── ingest.py           # Ingestion pipeline
│   └── static/
│       └── index.html          # Single-page UI
├── eval/
│   ├── questions.jsonl         # Evaluation questions with expected file paths
│   └── run_eval.py             # Retrieval evaluation
├── tests/
├── data/                       # Cloned repos (created at runtime, git-ignored)
├── docker-compose.yml          # Qdrant service
├── pyproject.toml
└── .env
```

## Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) for dependency management
- Git
- Docker, to run Qdrant
- Ollama, with at least 16 GB RAM recommended for a 7B model

## Setup

### 1. Pull the Ollama models

```bash
ollama pull qwen2.5-coder:7b    # chat model
ollama pull nomic-embed-text    # embedding model (768 dimensions)
curl http://localhost:11434/v1/models
```

### 2. Install dependencies

```bash
uv sync
```

### 3. Start Qdrant

```bash
docker compose up -d
```

The Qdrant dashboard is at `http://localhost:6333/dashboard`.

### 4. Configure the environment

Create `.env` in the project root:

```env
LLM_MODEL=qwen2.5-coder:7b
EMBEDDING_MODEL=nomic-embed-text
EMBEDDING_DIM=768
```

## Configuration

All settings are defined in `app/core/config.py` and can be overridden with environment variables or `.env`.

| Setting | Default | Description |
|---|---|---|
| `llm_base_url` | `http://localhost:11434/v1` | OpenAI-compatible endpoint for the chat model |
| `llm_api_key` | `ollama` | Placeholder key for Ollama |
| `llm_model` | `qwen2.5-coder:7b` | Chat model used for answers |
| `embedding_base_url` | `http://localhost:11434/v1` | Endpoint for embeddings |
| `embedding_api_key` | `ollama` | Placeholder key for Ollama |
| `embedding_model` | `nomic-embed-text` | Embedding model |
| `embedding_dim` | `768` | Must match the embedding model's output size |
| `qdrant_url` | `http://localhost:6333` | Qdrant server URL |
| `collection` | `code_chunks` | Qdrant collection name |
| `chunk_max_lines` | `60` | Maximum lines per chunk |
| `chunk_overlap` | `10` | Lines shared between adjacent chunks |
| `top_k` | `8` | Number of chunks retrieved per question |
| `data_dir` | `data/repos` | Where cloned repositories are stored |

**Important:** if you change `embedding_model`, change `embedding_dim` to match and delete the Qdrant collection, then re-ingest. Vectors from different models cannot be mixed.

## Running the app

```bash
uv run uvicorn app.main:app
```

Then open:

- `http://localhost:8000`: web UI
- `http://localhost:8000/docs`: interactive API docs

Avoid `--reload` during ingestion. Reloads restart the server and erase in-memory job status.

## Usage

### Using the web UI

1. Enter a repo ID (for example `demo`) and a public HTTPS Git URL.
2. Click **Start indexing** and wait for the status to show "Done".
3. Type a question and click **Ask**.

### Using curl

```bash
# Start ingestion (returns 202 with status "queued")
curl -X POST localhost:8000/repos -H "Content-Type: application/json" \
  -d '{"repo_id":"demo","url":"https://github.com/tiangolo/full-stack-fastapi-template"}'

# Check status: queued -> running -> done (or failed)
curl localhost:8000/repos/demo

# Ask a question
curl -X POST localhost:8000/ask -H "Content-Type: application/json" \
  -d '{"repo_id":"demo","question":"Where is user authentication handled?"}'
```

## API reference

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Web UI |
| `GET` | `/health` | Health check |
| `POST` | `/repos` | Start indexing a repository (returns `202`) |
| `GET` | `/repos/{repo_id}` | Get ingestion status |
| `POST` | `/ask` | Ask a question about an indexed repository |

### `POST /repos`

Request:

```json
{
  "repo_id": "demo",
  "url": "https://github.com/tiangolo/full-stack-fastapi-template"
}
```

- `repo_id`: 1 to 64 characters, letters, digits, `_`, or `-`
- `url`: must start with `https://`

Response (`202`):

```json
{ "repo_id": "demo", "status": "queued" }
```

### `GET /repos/{repo_id}`

Possible responses:

```json
{ "status": "running" }
{ "status": "done", "chunks": 412 }
{ "status": "failed", "error": "..." }
```

Returns `404` with `Unknown repo` if the ID was never ingested in the current server process.

### `POST /ask`

Request:

```json
{
  "repo_id": "demo",
  "question": "Where is user authentication handled?"
}
```

- `question`: 3 to 1000 characters

Response:

```json
{
  "answer": "Authentication is handled in ... ... ",
  "citations": [
    {
      "path": "backend/app/core/security.py",
      "start_line": 1,
      "end_line": 60,
      "score": 0.61
    }
  ]
}
```

Citation numbers in the answer match the order of the `citations` list.

## How it works

1. **Clone:** `loader.clone_repo` runs a shallow `git clone` (or `git pull` if the repo already exists). The URL must use `https://`, and `--` prevents it from being read as a Git option.
2. **Filter:** `loader.iter_source_files` keeps common source and config files, and skips dependency folders, build output, lock files, binary files, and files over 200 KB.
3. **Chunk:** `chunker.chunk_file` splits each file into overlapping line windows. Each chunk is prefixed with its file path so the embedding captures context.
4. **Embed:** `Embedder` sends chunks to Ollama in batches of 32.
5. **Store:** `VectorStore` deletes the repo's old points and upserts new ones with deterministic IDs. Each point stores `repo_id`, `path`, line range, and text.
6. **Retrieve:** a question is embedded and the top `top_k` chunks for the repo are returned by cosine similarity.
7. **Generate:** `Generator` sends the chunks and question to the chat model with a system prompt that restricts answers to the provided snippets and requires `[n]` citations.

## Evaluation

Add questions to `eval/questions.jsonl`, one JSON object per line:

```json
{"question": "Where is JWT token creation handled?", "expected_path": "backend/app/core/security.py"}
```

Index the repo under `repo_id` `demo` first, then run:

```bash
uv run python -m eval.run_eval
```

The script reports:

- **Hit rate@k:** the share of questions where the expected file appears in the top `k` results
- **MRR:** the mean reciprocal rank of the first correct result

Record the baseline before changing chunking, models, or search, then compare after each change.

## Troubleshooting

| Problem | Fix |
|---|---|
| `uv add` fails with DNS or timeout errors | Check your network, VPN, or proxy. Try `$env:UV_HTTP_TIMEOUT = "120"` on Windows. |
| `{"detail":"Unknown repo"}` | The server restarted or the ingest was never started. Post to `/repos` again without `--reload`. |
| Status stays `running` for a long time | Embedding is slow on CPU. Check that Ollama is running and watch the uvicorn logs. |
| Status is `failed` | Read the `error` field. Common causes: invalid URL, no network access to GitHub, or Ollama not running. |
| Connection refused on port 6333 | Run `docker compose up -d` and confirm with `docker compose ps`. |
| Connection refused on port 11434 | Start Ollama with `ollama serve`. |
| Dimension mismatch error from Qdrant | Set `EMBEDDING_DIM` to match the model, delete the collection (`curl -X DELETE localhost:6333/collections/code_chunks`), and re-ingest. |
| Answers ignore later snippets | Increase the context window. Create a Modelfile with `PARAMETER num_ctx 8192`, run `ollama create`, and set `LLM_MODEL` to the new name. |
| Calling the API from Docker | Use `http://host.docker.internal:11434/v1` as the Ollama base URL. On Linux, add `extra_hosts: ["host.docker.internal:host-gateway"]`. |

## Limitations

- **In-memory job status:** job state is lost when the server restarts. Use ARQ or Celery for durable jobs.
- **Full re-index:** every ingest rebuilds the repo's index. Incremental indexing is not implemented yet.
- **Line-based chunking:** chunks can split functions and classes. Tree-sitter chunking is a planned improvement.
- **Vector search only:** there is no keyword (BM25) search, so exact identifiers can rank poorly.
- **No authentication:** the API is open. Add an API key dependency before exposing it.
- **Public HTTPS repos only:** private repositories and SSH URLs are not supported.
- **Local model quality:** smaller models follow citation instructions less reliably than larger hosted models.

## Roadmap

- Tree-sitter chunking by function and class
- Hybrid search (vector + BM25) with Reciprocal Rank Fusion
- Reranking of retrieved candidates
- Streaming answers with Server-Sent Events
- Incremental indexing with per-file content hashes
- API key authentication
- Durable background jobs with ARQ or Celery
- Tests for the chunker, loader, and API endpoints
- Dockerfile for the API service

## License

Add a license file before publishing this project. For example, MIT or Apache-2.0.
