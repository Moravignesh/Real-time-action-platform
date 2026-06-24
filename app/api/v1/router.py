from fastapi import APIRouter
from app.api.v1.endpoints import auth, auctions, bids, analytics, users

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(auctions.router, prefix="/auctions", tags=["Auctions"])
api_router.include_router(bids.router, prefix="/bids", tags=["Bids"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])
api_router.include_router(users.router, prefix="/users", tags=["Users"])
