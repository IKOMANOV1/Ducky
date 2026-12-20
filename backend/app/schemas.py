from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: int
    email: str
    role: str
    is_active: bool
    created_at: datetime

    @classmethod
    def from_model(cls, u) -> "UserOut":
        return cls(id=u.id, email=u.email, role=u.role.name, is_active=u.is_active, created_at=u.created_at)


class RoleChangeIn(BaseModel):
    role: str


class BlockIn(BaseModel):
    hours: int = Field(ge=1, le=24 * 30)


class CoinOut(BaseModel):
    symbol: str
    name: str


class CandleOut(BaseModel):
    t: int
    o: float
    h: float
    l: float
    c: float
    v: float
    rsi: float | None = None
