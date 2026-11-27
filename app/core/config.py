from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Ollama's OpenAI-compatible endpoint (no real API key needed)
    llm_base_url: str = "http://localhost:11434/v1"
    llm_api_key: str = "ollama"
    llm_model: str = "qwen2.5-coder:7b"

    embedding_base_url: str = "http://localhost:11434/v1"
    embedding_api_key: str = "ollama"
    embedding_model: str = "nomic-embed-text"
    embedding_dim: int = 768          # must match the embedding model

    qdrant_url: str = "http://localhost:6333"
    collection: str = "code_chunks"
    chunk_max_lines: int = 60
    chunk_overlap: int = 10
    top_k: int = 8
    data_dir: Path = Path("data/repos")

settings = Settings()
