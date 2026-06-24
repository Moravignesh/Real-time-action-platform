from sqlalchemy import Column, String, Boolean, Enum as SAEnum
from sqlalchemy.orm import relationship
import enum
from app.models.base import BaseModel


class UserRole(str, enum.Enum):
    admin = "admin"
    user = "user"


class User(BaseModel):
    __tablename__ = "users"

    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=True)
    role = Column(SAEnum(UserRole), default=UserRole.user, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    is_suspended = Column(Boolean, default=False, nullable=False)

    # Relationships
    auctions = relationship("Auction", back_populates="creator", foreign_keys="Auction.creator_id")
    bids = relationship("Bid", back_populates="bidder")
    won_auctions = relationship("AuctionWinner", back_populates="winner")
    auto_bids = relationship("AutoBid", back_populates="user")
