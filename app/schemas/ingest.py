from pydantic import BaseModel, Field, HttpUrl

class IngestRequest(BaseModel):
    repo_id: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,64}$")
    url: HttpUrl
