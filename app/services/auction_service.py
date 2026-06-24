from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from sqlalchemy.orm import selectinload
from typing import Optional, List
from uuid import UUID
from datetime import datetime, timezone
from decimal import Decimal
from fastapi import HTTPException

from app.models.auction import Auction, AuctionStatus
from app.models.bid import Bid, AuctionWinner
from app.models.user import User, UserRole
from app.schemas.auction import AuctionCreate, AuctionUpdate, AuctionFilters


class AuctionService:

    @staticmethod
    def _make_aware(dt: datetime) -> datetime:
        """Ensure datetime is timezone-aware (UTC)."""
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt

    @staticmethod
    async def create_auction(db: AsyncSession, data: AuctionCreate, creator_id: UUID) -> Auction:
        now = datetime.now(timezone.utc)
        start = AuctionService._make_aware(data.start_time)
        end = AuctionService._make_aware(data.end_time)

        # Determine initial status
        if end <= now:
            raise HTTPException(status_code=400, detail="end_time must be in the future")

        status = AuctionStatus.active if start <= now else AuctionStatus.draft

        auction = Auction(
            title=data.title,
            description=data.description,
            starting_price=data.starting_price,
            current_price=data.starting_price,
            start_time=start,
            end_time=end,
            category=data.category,
            creator_id=creator_id,
            status=status,
        )
        db.add(auction)
        await db.flush()
        await db.refresh(auction)
        return auction

    @staticmethod
    async def get_auction(db: AsyncSession, auction_id: UUID) -> Optional[Auction]:
        result = await db.execute(
            select(Auction)
            .options(selectinload(Auction.creator), selectinload(Auction.bids))
            .where(Auction.id == auction_id)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_auctions(db: AsyncSession, filters: AuctionFilters) -> List[Auction]:
        query = select(Auction).options(selectinload(Auction.creator))

        conditions = []
        if filters.title:
            conditions.append(Auction.title.ilike(f"%{filters.title}%"))
        if filters.category:
            conditions.append(Auction.category == filters.category)
        if filters.status:
            conditions.append(Auction.status == filters.status)
        if filters.min_price is not None:
            conditions.append(Auction.current_price >= filters.min_price)
        if filters.max_price is not None:
            conditions.append(Auction.current_price <= filters.max_price)

        if conditions:
            query = query.where(and_(*conditions))

        query = query.offset(filters.skip).limit(filters.limit).order_by(Auction.created_at.desc())
        result = await db.execute(query)
        return result.scalars().all()

    @staticmethod
    async def update_auction(
        db: AsyncSession, auction_id: UUID, data: AuctionUpdate, current_user: User
    ) -> Auction:
        result = await db.execute(select(Auction).where(Auction.id == auction_id))
        auction = result.scalar_one_or_none()
        if not auction:
            raise HTTPException(status_code=404, detail="Auction not found")

        if current_user.role != UserRole.admin and auction.creator_id != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized to update this auction")

        if auction.status not in (AuctionStatus.draft, AuctionStatus.active):
            raise HTTPException(status_code=400, detail="Cannot update a completed or cancelled auction")

        for field, value in data.model_dump(exclude_none=True).items():
            setattr(auction, field, value)

        await db.flush()
        await db.refresh(auction)
        return auction

    @staticmethod
    async def cancel_auction(db: AsyncSession, auction_id: UUID, current_user: User) -> Auction:
        result = await db.execute(select(Auction).where(Auction.id == auction_id))
        auction = result.scalar_one_or_none()
        if not auction:
            raise HTTPException(status_code=404, detail="Auction not found")

        if current_user.role != UserRole.admin and auction.creator_id != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized")

        if auction.status == AuctionStatus.completed:
            raise HTTPException(status_code=400, detail="Cannot cancel a completed auction")

        auction.status = AuctionStatus.cancelled
        await db.flush()
        await db.refresh(auction)
        return auction

    @staticmethod
    async def suspend_auction(db: AsyncSession, auction_id: UUID) -> Auction:
        result = await db.execute(select(Auction).where(Auction.id == auction_id))
        auction = result.scalar_one_or_none()
        if not auction:
            raise HTTPException(status_code=404, detail="Auction not found")

        auction.status = AuctionStatus.suspended
        await db.flush()
        await db.refresh(auction)
        return auction

    @staticmethod
    async def complete_auction(db: AsyncSession, auction_id: UUID) -> Optional[AuctionWinner]:
        result = await db.execute(
            select(Auction)
            .options(selectinload(Auction.bids))
            .where(Auction.id == auction_id)
        )
        auction = result.scalar_one_or_none()
        if not auction or auction.status != AuctionStatus.active:
            return None

        auction.status = AuctionStatus.completed

        bid_result = await db.execute(
            select(Bid)
            .where(Bid.auction_id == auction_id)
            .order_by(Bid.amount.desc())
            .limit(1)
        )
        highest_bid = bid_result.scalar_one_or_none()

        if highest_bid:
            winner = AuctionWinner(
                auction_id=auction_id,
                winner_id=highest_bid.bidder_id,
                winning_bid=highest_bid.amount,
            )
            db.add(winner)
            await db.flush()
            await db.refresh(winner)
            return winner

        await db.flush()
        return None