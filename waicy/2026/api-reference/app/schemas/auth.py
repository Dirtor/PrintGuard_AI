from __future__ import annotations

from pydantic import BaseModel, Field, validator


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=32)
    password: str = Field(..., min_length=8, max_length=128)

    @validator("username")
    def username_strip(cls, value: str) -> str:
        return value.strip()


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str


class UserOut(BaseModel):
    id: int
    username: str

    class Config:
        orm_mode = True
