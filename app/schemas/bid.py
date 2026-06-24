from pydantic import BaseModel, Field
from typing import Optional
from uuid import UUID
from datetime import datetime
from decimal import Decimal


class BidCreate(BaseModel):
    auction_id: UUID
    amount: Decimal = Field(..., gt=0)


class BidResponse(BaseModel):
    id: UUID
    auction_id: UUID
    bidder_id: UUID
    amount: Decimal
    is_auto: bool
    timestamp: datetime

    model_config = {"from_attributes": True}


class BidWithUser(BidResponse):
    bidder_username: Optional[str] = None

    model_config = {"from_attributes": True}


class AutoBidCreate(BaseModel):
    auction_id: UUID
    max_amount: Decimal = Field(..., gt=0)


class AutoBidResponse(BaseModel):
    id: UUID
    auction_id: UUID
    user_id: UUID
    max_amount: Decimal
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class AuctionWinnerResponse(BaseModel):
    id: UUID
    auction_id: UUID
    winner_id: UUID
    winning_bid: Decimal
    completion_time: datetime

    model_config = {"from_attributes": True}
