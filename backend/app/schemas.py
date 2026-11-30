from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models import Role, TicketStatus, TicketType

# Naming convention: *Create = data the client sends, *Read = data the API returns.


class UserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    role: Role
    created_at: datetime


class UserSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TicketCreate(BaseModel):
    type: TicketType
    subject: str = Field(min_length=5, max_length=200)
    description: str = Field(min_length=10, max_length=5000)


class TicketRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tracking_number: str
    type: TicketType
    subject: str
    description: str
    status: TicketStatus
    created_at: datetime
    updated_at: datetime


class TicketWithUsers(TicketRead):
    citizen: UserSummary
    officer: UserSummary | None


class StatusUpdate(BaseModel):
    status: TicketStatus


class ReplyCreate(BaseModel):
    message: str = Field(min_length=5, max_length=5000)


class ReplyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    message: str
    author: UserSummary
    created_at: datetime


class TicketDetail(TicketRead):
    replies: list[ReplyRead]
