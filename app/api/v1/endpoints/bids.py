from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from uuid import UUID

from app.db.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.bid import BidCreate, BidResponse, BidWithUser, AutoBidCreate, AutoBidResponse, AuctionWinnerResponse
from app.services.bid_service import BidService

router = APIRouter()


@router.post("/", response_model=BidResponse, status_code=201)
async def place_bid(
    bid_data: BidCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Place a bid on an auction (REST fallback — prefer WebSocket)."""
    bid = await BidService.place_bid(db, bid_data, current_user)

    # Process auto-bids
    await BidService.process_auto_bids(db, bid_data.auction_id, bid_data.amount, current_user.id)
    return bid


@router.get("/{auction_id}", response_model=List[BidResponse])
async def get_auction_bids(
    auction_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get all bids for an auction."""
    return await BidService.get_bids_for_auction(db, auction_id)


@router.get("/me/history", response_model=List[BidResponse])
async def my_bid_history(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get current user's bid history."""
    return await BidService.get_user_bids(db, current_user.id)


@router.get("/me/won", response_model=List[AuctionWinnerResponse])
async def my_won_auctions(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get auctions won by current user."""
    return await BidService.get_user_won_auctions(db, current_user.id)


@router.post("/auto", response_model=AutoBidResponse, status_code=201)
async def set_auto_bid(
    data: AutoBidCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Set up automatic bidding up to a maximum amount."""
    return await BidService.set_auto_bid(db, data, current_user)
