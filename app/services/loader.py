import subprocess
from pathlib import Path
from collections.abc import Iterator

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "dist", "build",
             "__pycache__", ".next", "target"}
SKIP_FILES = {"package-lock.json", "yarn.lock", "poetry.lock", "uv.lock", "pnpm-lock.yaml"}
ALLOWED_EXT = {".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".go", ".rs",
               ".md", ".toml", ".yaml", ".yml", ".sql"}
MAX_BYTES = 200_000

def clone_repo(url: str, dest: Path) -> None:
    if not url.startswith("https://"):
        raise ValueError("Only https:// repo URLs are allowed")
    if dest.exists():
        subprocess.run(["git", "-C", str(dest), "pull", "--ff-only"], check=True)
    else:
        dest.parent.mkdir(parents=True, exist_ok=True)
        # "--" stops the URL from being read as a git option
        subprocess.run(["git", "clone", "--depth", "1", "--", url, str(dest)], check=True)

def iter_source_files(root: Path) -> Iterator[tuple[str, str]]:
    """Yield (relative_path, content) for files worth indexing."""
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if p.name in SKIP_FILES or p.suffix not in ALLOWED_EXT:
            continue
        if p.stat().st_size > MAX_BYTES:
            continue
        try:
            yield rel.as_posix(), p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
