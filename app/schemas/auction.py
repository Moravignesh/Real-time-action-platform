from pydantic import BaseModel, Field, field_validator, model_validator
from typing import Optional, List
from uuid import UUID
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from app.models.auction import AuctionStatus, AuctionCategory
from app.schemas.user import UserResponse


class AuctionCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200, example="Vintage MacBook Pro")
    description: Optional[str] = Field(None, example="Excellent condition, 16GB RAM")
    starting_price: Decimal = Field(..., gt=0, example=500.00)
    start_time: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        example=(datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ"),
    )
    end_time: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc) + timedelta(days=1),
        example=(datetime.now(timezone.utc) + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
    )
    category: AuctionCategory = Field(..., example="electronics")

    @model_validator(mode="after")
    def end_must_be_after_start(self):
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be strictly after start_time")
        min_duration = timedelta(minutes=1)
        if (self.end_time - self.start_time) < min_duration:
            raise ValueError("Auction must run for at least 1 minute")
        return self


class AuctionUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=3, max_length=200)
    description: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    category: Optional[AuctionCategory] = None


class AuctionResponse(BaseModel):
    id: UUID
    title: str
    description: Optional[str]
    starting_price: Decimal
    current_price: Decimal
    start_time: datetime
    end_time: datetime
    category: AuctionCategory
    status: AuctionStatus
    creator_id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AuctionDetailResponse(AuctionResponse):
    creator: Optional[UserResponse] = None
    bid_count: int = 0

    model_config = {"from_attributes": True}


class AuctionFilters(BaseModel):
    title: Optional[str] = None
    category: Optional[AuctionCategory] = None
    status: Optional[AuctionStatus] = None
    min_price: Optional[Decimal] = None
    max_price: Optional[Decimal] = None
    skip: int = 0
    limit: int = Field(default=20, le=100)