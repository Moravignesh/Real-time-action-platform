from sqlalchemy import Column, Numeric, DateTime, ForeignKey, func, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class Bid(BaseModel):
    __tablename__ = "bids"

    auction_id = Column(UUID(as_uuid=True), ForeignKey("auctions.id", ondelete="CASCADE"), nullable=False, index=True)
    bidder_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    amount = Column(Numeric(12, 2), nullable=False)
    is_auto = Column(Boolean, default=False)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    auction = relationship("Auction", back_populates="bids")
    bidder = relationship("User", back_populates="bids")


class AuctionWinner(BaseModel):
    __tablename__ = "auction_winners"

    auction_id = Column(UUID(as_uuid=True), ForeignKey("auctions.id"), nullable=False, unique=True, index=True)
    winner_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    winning_bid = Column(Numeric(12, 2), nullable=False)
    completion_time = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    auction = relationship("Auction", back_populates="winner")
    winner = relationship("User", back_populates="won_auctions")


class AutoBid(BaseModel):
    __tablename__ = "auto_bids"

    auction_id = Column(UUID(as_uuid=True), ForeignKey("auctions.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    max_amount = Column(Numeric(12, 2), nullable=False)
    is_active = Column(Boolean, default=True)

    # Relationships
    auction = relationship("Auction", back_populates="auto_bids")
    user = relationship("User", back_populates="auto_bids")
