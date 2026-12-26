# Request and response shapes used by the API

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1)


class AskResponse(BaseModel):
    route: str
    answer: str
    sql: str | None = None
    files: list[str] = []


class FetchRequest(BaseModel):
    url: str = Field(..., min_length=1)


class TableRequest(BaseModel):
    file: str = Field(..., description="Path inside data/, e.g. uploads/titanic_.csv")
