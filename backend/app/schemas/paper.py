from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field

class PaperOut(BaseModel):
    id: UUID
    title: str
    authors: list
    abstract: str | None
    publication_year: int | None
    venue: str | None
    keywords: list
    extraction_status: str
    created_at: datetime
    model_config = {"from_attributes": True}

class PaperUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=1000)
    authors: list[str] | None = None
    abstract: str | None = None
    publication_year: int | None = Field(default=None, ge=1000, le=2200)
    venue: str | None = None
    keywords: list[str] | None = None
