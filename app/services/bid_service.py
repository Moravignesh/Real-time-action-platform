from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from typing import List, Optional
from uuid import UUID
from datetime import datetime, timezone
from decimal import Decimal
from fastapi import HTTPException

from app.models.auction import Auction, AuctionStatus
from app.models.bid import Bid, AutoBid, AuctionWinner
from app.models.user import User
from app.schemas.bid import BidCreate, AutoBidCreate


def _make_aware(dt: datetime) -> datetime:
    """Ensure datetime is timezone-aware (UTC)."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


class BidService:

    @staticmethod
    async def place_bid(
        db: AsyncSession, bid_data: BidCreate, bidder: User, is_auto: bool = False
    ) -> Bid:
        result = await db.execute(select(Auction).where(Auction.id == bid_data.auction_id))
        auction = result.scalar_one_or_none()

        if not auction:
            raise HTTPException(status_code=404, detail="Auction not found")

        # Check status
        if auction.status != AuctionStatus.active:
            raise HTTPException(
                status_code=400,
                detail=f"Auction is not active (current status: {auction.status})"
            )

        # Check end time (handles naive vs aware datetimes)
        now = datetime.now(timezone.utc)
        end_time = _make_aware(auction.end_time)
        if now >= end_time:
            # Auto-mark as completed if scheduler hasn't caught it yet
            auction.status = AuctionStatus.completed
            await db.flush()
            raise HTTPException(status_code=400, detail="Auction has already ended")

        # Validate bid amount
        if bid_data.amount <= auction.current_price:
            raise HTTPException(
                status_code=400,
                detail=f"Bid amount must be higher than current price: {auction.current_price}",
            )

        # Can't bid on own auction
        if auction.creator_id == bidder.id:
            raise HTTPException(status_code=400, detail="Cannot bid on your own auction")

        bid = Bid(
            auction_id=bid_data.auction_id,
            bidder_id=bidder.id,
            amount=bid_data.amount,
            is_auto=is_auto,
        )
        db.add(bid)

        # Update current price on auction
        auction.current_price = bid_data.amount
        await db.flush()
        await db.refresh(bid)
        return bid

    @staticmethod
    async def get_bids_for_auction(db: AsyncSession, auction_id: UUID) -> List[Bid]:
        result = await db.execute(
            select(Bid)
            .options(selectinload(Bid.bidder))
            .where(Bid.auction_id == auction_id)
            .order_by(Bid.timestamp.desc())
        )
        return result.scalars().all()

    @staticmethod
    async def get_user_bids(db: AsyncSession, user_id: UUID) -> List[Bid]:
        result = await db.execute(
            select(Bid)
            .options(selectinload(Bid.auction))
            .where(Bid.bidder_id == user_id)
            .order_by(Bid.timestamp.desc())
        )
        return result.scalars().all()

    @staticmethod
    async def get_user_won_auctions(db: AsyncSession, user_id: UUID) -> List[AuctionWinner]:
        result = await db.execute(
            select(AuctionWinner)
            .options(selectinload(AuctionWinner.auction))
            .where(AuctionWinner.winner_id == user_id)
        )
        return result.scalars().all()

    @staticmethod
    async def set_auto_bid(db: AsyncSession, data: AutoBidCreate, user: User) -> AutoBid:
        result = await db.execute(select(Auction).where(Auction.id == data.auction_id))
        auction = result.scalar_one_or_none()
        if not auction:
            raise HTTPException(status_code=404, detail="Auction not found")
        if auction.status != AuctionStatus.active:
            raise HTTPException(status_code=400, detail="Auction is not active")
        if data.max_amount <= auction.current_price:
            raise HTTPException(
                status_code=400,
                detail=f"Max amount must be higher than current price: {auction.current_price}"
            )
        if auction.creator_id == user.id:
            raise HTTPException(status_code=400, detail="Cannot auto-bid on your own auction")

        # Update if exists, else create
        result = await db.execute(
            select(AutoBid).where(
                AutoBid.auction_id == data.auction_id,
                AutoBid.user_id == user.id,
            )
        )
        existing = result.scalar_one_or_none()
        if existing:
            existing.max_amount = data.max_amount
            existing.is_active = True
            await db.flush()
            await db.refresh(existing)
            return existing

        auto_bid = AutoBid(
            auction_id=data.auction_id,
            user_id=user.id,
            max_amount=data.max_amount,
        )
        db.add(auto_bid)
        await db.flush()
        await db.refresh(auto_bid)
        return auto_bid

    @staticmethod
    async def process_auto_bids(
        db: AsyncSession, auction_id: UUID, current_price: Decimal, triggering_bidder_id: UUID
    ) -> Optional[Bid]:
        """Process auto bids after a new manual bid."""
        result = await db.execute(
            select(AutoBid)
            .options(selectinload(AutoBid.user))
            .where(
                AutoBid.auction_id == auction_id,
                AutoBid.is_active == True,
                AutoBid.user_id != triggering_bidder_id,
                AutoBid.max_amount > current_price,
            )
            .order_by(AutoBid.max_amount.desc())
        )
        auto_bids = result.scalars().all()
        if not auto_bids:
            return None

        top_auto = auto_bids[0]
        new_bid_amount = min(current_price + Decimal("1.00"), top_auto.max_amount)

        bid = await BidService.place_bid(
            db,
            BidCreate(auction_id=auction_id, amount=new_bid_amount),
            top_auto.user,
            is_auto=True,
        )
        return bid