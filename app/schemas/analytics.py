from pydantic import BaseModel
from typing import List, Optional
from decimal import Decimal


class TopBidder(BaseModel):
    user_id: str
    username: str
    total_bids: int
    total_amount: Decimal


class CategoryStat(BaseModel):
    category: str
    auction_count: int
    total_bids: int


class AnalyticsDashboard(BaseModel):
    total_auctions: int
    active_auctions: int
    completed_auctions: int
    cancelled_auctions: int
    total_bids: int
    highest_auction_value: Optional[Decimal]
    total_revenue: Optional[Decimal]
    top_bidders: List[TopBidder]
    popular_categories: List[CategoryStat]
