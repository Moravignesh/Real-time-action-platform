"""
Seed script: creates admin user and sample auctions.
Run with: python seed.py
"""
import asyncio
from datetime import datetime, timezone, timedelta
from decimal import Decimal

from app.db.database import AsyncSessionLocal, create_tables
from app.models.user import User, UserRole
from app.models.auction import Auction, AuctionStatus, AuctionCategory
from app.core.security import get_password_hash


async def seed():
    await create_tables()

    async with AsyncSessionLocal() as db:
        # Create admin
        admin = User(
            username="admin",
            email="admin@auction.com",
            full_name="Platform Admin",
            hashed_password=get_password_hash("admin123"),
            role=UserRole.admin,
            is_active=True,
        )
        db.add(admin)

        # Create sample user
        user1 = User(
            username="alice",
            email="alice@example.com",
            full_name="Alice Smith",
            hashed_password=get_password_hash("alice123"),
            role=UserRole.user,
            is_active=True,
        )
        db.add(user1)

        user2 = User(
            username="bob",
            email="bob@example.com",
            full_name="Bob Jones",
            hashed_password=get_password_hash("bob123"),
            role=UserRole.user,
            is_active=True,
        )
        db.add(user2)

        await db.flush()

        now = datetime.now(timezone.utc)

        # Sample auctions
        auctions = [
            Auction(
                title="Vintage MacBook Pro 2019",
                description="Excellent condition, 16GB RAM, 512GB SSD",
                starting_price=Decimal("800.00"),
                current_price=Decimal("800.00"),
                start_time=now - timedelta(hours=2),
                end_time=now + timedelta(hours=22),
                category=AuctionCategory.electronics,
                status=AuctionStatus.active,
                creator_id=user1.id,
            ),
            Auction(
                title="Rolex Submariner Watch",
                description="Stainless steel, automatic movement",
                starting_price=Decimal("5000.00"),
                current_price=Decimal("5000.00"),
                start_time=now - timedelta(hours=1),
                end_time=now + timedelta(days=2),
                category=AuctionCategory.jewelry,
                status=AuctionStatus.active,
                creator_id=user2.id,
            ),
            Auction(
                title="Rare Baseball Card Collection",
                description="1952 Topps Mickey Mantle PSA 5",
                starting_price=Decimal("10000.00"),
                current_price=Decimal("10000.00"),
                start_time=now + timedelta(hours=5),
                end_time=now + timedelta(days=7),
                category=AuctionCategory.collectibles,
                status=AuctionStatus.draft,
                creator_id=user1.id,
            ),
        ]
        for a in auctions:
            db.add(a)

        await db.commit()
        print("✅ Seed complete!")
        print("Admin: admin / admin123")
        print("User 1: alice / alice123")
        print("User 2: bob / bob123")


if __name__ == "__main__":
    asyncio.run(seed())
