import asyncio
import logging
from datetime import datetime, timezone
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db.database import AsyncSessionLocal
from app.models.auction import Auction, AuctionStatus
from app.models.bid import AuctionWinner
from app.services.auction_service import AuctionService
from app.websockets.manager import manager

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


async def check_and_complete_auctions():
    """Check for ended auctions and complete them automatically."""
    async with AsyncSessionLocal() as db:
        try:
            now = datetime.now(timezone.utc)

            # Find active auctions whose end_time has passed
            result = await db.execute(
                select(Auction).where(
                    Auction.status == AuctionStatus.active,
                    Auction.end_time <= now.replace(tzinfo=None),
                )
            )
            ended_auctions = result.scalars().all()

            for auction in ended_auctions:
                logger.info(f"Auto-completing auction: {auction.id} - {auction.title}")
                winner = await AuctionService.complete_auction(db, auction.id)
                await db.commit()

                # Notify WebSocket clients
                notification = {
                    "type": "auction_ended",
                    "auction_id": str(auction.id),
                    "title": auction.title,
                }
                if winner:
                    notification["winner_id"] = str(winner.winner_id)
                    notification["winning_bid"] = float(winner.winning_bid)

                    # Notify winner personally
                    await manager.send_to_user(str(winner.winner_id), {
                        "type": "auction_won",
                        "auction_id": str(auction.id),
                        "title": auction.title,
                        "winning_bid": float(winner.winning_bid),
                        "message": f"Congratulations! You won '{auction.title}' with a bid of {winner.winning_bid}!",
                    })
                else:
                    notification["message"] = "Auction ended with no bids"

                await manager.broadcast_to_auction(str(auction.id), notification)

        except Exception as e:
            logger.error(f"Error in auction completion scheduler: {e}")
            await db.rollback()


async def check_ending_soon_auctions():
    """Notify users when an auction is ending in 5 minutes."""
    async with AsyncSessionLocal() as db:
        try:
            from datetime import timedelta
            now = datetime.now(timezone.utc)
            soon = now + timedelta(minutes=5)

            result = await db.execute(
                select(Auction).where(
                    Auction.status == AuctionStatus.active,
                    Auction.end_time >= now.replace(tzinfo=None),
                    Auction.end_time <= soon.replace(tzinfo=None),
                )
            )
            ending_auctions = result.scalars().all()

            for auction in ending_auctions:
                await manager.broadcast_to_auction(str(auction.id), {
                    "type": "auction_ending_soon",
                    "auction_id": str(auction.id),
                    "title": auction.title,
                    "end_time": auction.end_time.isoformat(),
                    "message": "⏰ This auction ends in less than 5 minutes!",
                })

        except Exception as e:
            logger.error(f"Error in ending-soon scheduler: {e}")


async def activate_scheduled_auctions():
    """Activate auctions whose start_time has arrived."""
    async with AsyncSessionLocal() as db:
        try:
            now = datetime.now(timezone.utc)
            result = await db.execute(
                select(Auction).where(
                    Auction.status == AuctionStatus.draft,
                    Auction.start_time <= now.replace(tzinfo=None),
                )
            )
            auctions_to_activate = result.scalars().all()

            for auction in auctions_to_activate:
                auction.status = AuctionStatus.active
                logger.info(f"Activated auction: {auction.id} - {auction.title}")

                await manager.broadcast_to_auction(str(auction.id), {
                    "type": "auction_started",
                    "auction_id": str(auction.id),
                    "title": auction.title,
                    "message": "🔴 Auction is now live!",
                })

            if auctions_to_activate:
                await db.commit()

        except Exception as e:
            logger.error(f"Error in auction activation scheduler: {e}")
            await db.rollback()


def start_scheduler():
    """Start all background schedulers."""
    scheduler.add_job(
        check_and_complete_auctions,
        trigger=IntervalTrigger(seconds=30),
        id="complete_auctions",
        replace_existing=True,
    )
    scheduler.add_job(
        check_ending_soon_auctions,
        trigger=IntervalTrigger(seconds=60),
        id="ending_soon_auctions",
        replace_existing=True,
    )
    scheduler.add_job(
        activate_scheduled_auctions,
        trigger=IntervalTrigger(seconds=30),
        id="activate_auctions",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("Auction scheduler started.")


def stop_scheduler():
    """Stop all schedulers."""
    if scheduler.running:
        scheduler.shutdown()
        logger.info("Auction scheduler stopped.")