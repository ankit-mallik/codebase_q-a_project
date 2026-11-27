from pydantic import BaseModel, Field

class AskRequest(BaseModel):
    repo_id: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,64}$")
    question: str = Field(min_length=3, max_length=1000)

class Citation(BaseModel):
    path: str
    start_line: int
    end_line: int
    score: float

class AskResponse(BaseModel):
    answer: str
    citations: list[Citation]
