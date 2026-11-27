from dataclasses import dataclass

@dataclass
class Chunk:
    path: str
    start_line: int
    end_line: int
    text: str

def chunk_file(path: str, content: str, max_lines: int = 60, overlap: int = 10) -> list[Chunk]:
    lines = content.splitlines()
    chunks, start = [], 0
    while start < len(lines):
        end = min(start + max_lines, len(lines))
        body = "\n".join(lines[start:end])
        # The file path in the text helps the embedding model understand context
        chunks.append(Chunk(path, start + 1, end, f"# File: {path}\n{body}"))
        if end == len(lines):
            break
        start = end - overlap   # overlap keeps code near boundaries searchable
    return chunks
