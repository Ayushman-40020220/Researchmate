from pydantic import BaseModel, EmailStr, Field
from uuid import UUID

class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=200)

class LoginIn(BaseModel):
    email: EmailStr
    password: str

class UserUpdate(BaseModel):
    full_name: str = Field(min_length=1, max_length=200)

class UserOut(BaseModel):
    id: UUID
    email: EmailStr
    full_name: str
    model_config = {"from_attributes": True}

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
