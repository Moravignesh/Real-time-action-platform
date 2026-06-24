from sqlalchemy import Column, String, Text, Numeric, DateTime, Enum as SAEnum, ForeignKey, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import enum
from app.models.base import BaseModel


class AuctionStatus(str, enum.Enum):
    draft = "draft"
    active = "active"
    completed = "completed"
    cancelled = "cancelled"
    suspended = "suspended"


class AuctionCategory(str, enum.Enum):
    electronics = "electronics"
    fashion = "fashion"
    art = "art"
    vehicles = "vehicles"
    real_estate = "real_estate"
    collectibles = "collectibles"
    jewelry = "jewelry"
    sports = "sports"
    other = "other"


class Auction(BaseModel):
    __tablename__ = "auctions"

    title = Column(String(200), nullable=False, index=True)
    description = Column(Text, nullable=True)
    starting_price = Column(Numeric(12, 2), nullable=False)
    current_price = Column(Numeric(12, 2), nullable=False)
    start_time = Column(DateTime(timezone=True), nullable=False)
    end_time = Column(DateTime(timezone=True), nullable=False)
    category = Column(SAEnum(AuctionCategory), nullable=False)
    status = Column(SAEnum(AuctionStatus), default=AuctionStatus.draft, nullable=False)
    creator_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    is_featured = Column(Boolean, default=False)

    # Relationships
    creator = relationship("User", back_populates="auctions", foreign_keys=[creator_id])
    bids = relationship("Bid", back_populates="auction", cascade="all, delete-orphan")
    winner = relationship("AuctionWinner", back_populates="auction", uselist=False)
    auto_bids = relationship("AutoBid", back_populates="auction", cascade="all, delete-orphan")
