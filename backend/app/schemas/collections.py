from uuid import UUID
from pydantic import BaseModel, Field


class CollectionCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class CollectionUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class CollectionOut(BaseModel):
    id: UUID
    name: str
    paper_ids: list[UUID] = []


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
