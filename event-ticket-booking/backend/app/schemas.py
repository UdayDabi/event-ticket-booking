"""Request/response models (validation layer)."""
from datetime import datetime, timezone
from typing import Literal

from pydantic import (BaseModel, ConfigDict, EmailStr, Field, StrictInt,
                      field_validator)

Category = Literal["concert", "conference", "sports", "theatre"]


class RegisterRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=64)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    role: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


def to_naive_utc(value: datetime) -> datetime:
    """Normalise any datetime to naive UTC so DB comparisons are consistent."""
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


class EventIn(BaseModel):
    event_code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)
    venue: str = Field(min_length=1, max_length=200)
    category: Category
    date_time: datetime
    ticket_price: float = Field(ge=0)
    seats_available: int = Field(ge=0)

    @field_validator("date_time")
    @classmethod
    def _normalise(cls, value: datetime) -> datetime:
        return to_naive_utc(value)


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_code: str
    name: str
    venue: str
    category: str
    date_time: datetime
    ticket_price: float
    seats_available: int


class BookingRequest(BaseModel):
    # StrictInt rejects 1.5 (and "2") instead of silently converting.
    tickets: StrictInt = Field(ge=1)


class AddSeatsRequest(BaseModel):
    seats: StrictInt = Field(ge=1)


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    event_id: int
    tickets: int
    total_price: float
    booked_at: datetime
    status: str


class BookingWithEventOut(BookingOut):
    event: EventOut