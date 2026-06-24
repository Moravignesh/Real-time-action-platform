from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from decimal import Decimal
from typing import List

from app.models.auction import Auction, AuctionStatus
from app.models.bid import Bid, AuctionWinner
from app.models.user import User
from app.schemas.analytics import AnalyticsDashboard, TopBidder, CategoryStat


class AnalyticsService:

    @staticmethod
    async def get_dashboard(db: AsyncSession) -> AnalyticsDashboard:
        # Total auctions by status
        status_counts = await db.execute(
            select(Auction.status, func.count(Auction.id)).group_by(Auction.status)
        )
        status_map = {row[0]: row[1] for row in status_counts}

        total_auctions = sum(status_map.values())
        active_auctions = status_map.get(AuctionStatus.active, 0)
        completed_auctions = status_map.get(AuctionStatus.completed, 0)
        cancelled_auctions = status_map.get(AuctionStatus.cancelled, 0)

        # Total bids
        bid_count_result = await db.execute(select(func.count(Bid.id)))
        total_bids = bid_count_result.scalar() or 0

        # Highest auction value (winning bid)
        highest_result = await db.execute(select(func.max(AuctionWinner.winning_bid)))
        highest_value = highest_result.scalar()

        # Total revenue (sum of winning bids)
        revenue_result = await db.execute(select(func.sum(AuctionWinner.winning_bid)))
        total_revenue = revenue_result.scalar()

        # Top bidders (by number of bids)
        top_bidders_result = await db.execute(
            select(
                User.id,
                User.username,
                func.count(Bid.id).label("total_bids"),
                func.sum(Bid.amount).label("total_amount"),
            )
            .join(Bid, Bid.bidder_id == User.id)
            .group_by(User.id, User.username)
            .order_by(desc("total_bids"))
            .limit(10)
        )
        top_bidders = [
            TopBidder(
                user_id=str(row[0]),
                username=row[1],
                total_bids=row[2],
                total_amount=row[3] or Decimal("0"),
            )
            for row in top_bidders_result
        ]

        # Popular categories
        categories_result = await db.execute(
            select(
                Auction.category,
                func.count(Auction.id).label("auction_count"),
                func.count(Bid.id).label("total_bids"),
            )
            .outerjoin(Bid, Bid.auction_id == Auction.id)
            .group_by(Auction.category)
            .order_by(desc("auction_count"))
        )
        popular_categories = [
            CategoryStat(
                category=row[0],
                auction_count=row[1],
                total_bids=row[2] or 0,
            )
            for row in categories_result
        ]

        return AnalyticsDashboard(
            total_auctions=total_auctions,
            active_auctions=active_auctions,
            completed_auctions=completed_auctions,
            cancelled_auctions=cancelled_auctions,
            total_bids=total_bids,
            highest_auction_value=highest_value,
            total_revenue=total_revenue,
            top_bidders=top_bidders,
            popular_categories=popular_categories,
        )
