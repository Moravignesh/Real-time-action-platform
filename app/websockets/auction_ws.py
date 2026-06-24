import json
from fastapi import WebSocket, WebSocketDisconnect, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID
from datetime import datetime, timezone
from decimal import Decimal

from app.db.database import AsyncSessionLocal
from app.models.auction import Auction, AuctionStatus
from app.models.user import User
from app.models.bid import Bid
from app.schemas.bid import BidCreate
from app.services.bid_service import BidService
from app.core.security import decode_token
from app.websockets.manager import manager


async def auction_websocket_endpoint(websocket: WebSocket, auction_id: str):
    """
    WebSocket endpoint for real-time auction bidding.

    Flow:
    1. Client connects with JWT token as query param
    2. Server validates token and joins auction room
    3. Client sends bid messages
    4. Server validates and broadcasts updates to all clients
    5. On disconnect, client removed from room
    """
    token = websocket.query_params.get("token")
    user = None
    user_id = None

    if token:
        payload = decode_token(token)
        if payload:
            user_id = payload.get("sub")

    await manager.connect(websocket, auction_id, user_id)

    # Send welcome message with current auction state
    async with AsyncSessionLocal() as db:
        try:
            result = await db.execute(select(Auction).where(Auction.id == UUID(auction_id)))
            auction = result.scalar_one_or_none()
            if auction:
                await websocket.send_text(json.dumps({
                    "type": "auction_state",
                    "auction_id": auction_id,
                    "current_price": float(auction.current_price),
                    "status": auction.status,
                    "end_time": auction.end_time.isoformat(),
                    "viewers": manager.get_room_size(auction_id),
                }, default=str))
        except Exception as e:
            await websocket.send_text(json.dumps({"type": "error", "message": str(e)}))

    try:
        while True:
            data = await websocket.receive_text()

            try:
                message = json.loads(data)
            except json.JSONDecodeError:
                await websocket.send_text(json.dumps({"type": "error", "message": "Invalid JSON"}))
                continue

            msg_type = message.get("type")

            if msg_type == "place_bid":
                if not user_id:
                    await websocket.send_text(json.dumps({
                        "type": "error",
                        "message": "Authentication required to bid"
                    }))
                    continue

                amount = message.get("amount")
                if not amount:
                    await websocket.send_text(json.dumps({"type": "error", "message": "Amount required"}))
                    continue

                async with AsyncSessionLocal() as db:
                    try:
                        # Get user
                        user_result = await db.execute(select(User).where(User.id == UUID(user_id)))
                        user = user_result.scalar_one_or_none()
                        if not user:
                            await websocket.send_text(json.dumps({"type": "error", "message": "User not found"}))
                            continue

                        bid_data = BidCreate(auction_id=UUID(auction_id), amount=Decimal(str(amount)))
                        bid = await BidService.place_bid(db, bid_data, user)

                        # Check auto-bids
                        auto_bid = await BidService.process_auto_bids(
                            db, UUID(auction_id), Decimal(str(amount)), UUID(user_id)
                        )

                        await db.commit()

                        # Broadcast bid update to ALL clients in the room
                        await manager.broadcast_to_auction(auction_id, {
                            "type": "new_bid",
                            "auction_id": auction_id,
                            "bidder": user.username,
                            "amount": float(bid.amount),
                            "timestamp": bid.timestamp.isoformat() if bid.timestamp else datetime.utcnow().isoformat(),
                            "is_auto": bid.is_auto,
                        })

                        # If auto-bid was triggered, broadcast that too
                        if auto_bid:
                            auto_user_result = await db.execute(
                                select(User).where(User.id == auto_bid.bidder_id)
                            )
                            auto_user = auto_user_result.scalar_one_or_none()
                            await manager.broadcast_to_auction(auction_id, {
                                "type": "new_bid",
                                "auction_id": auction_id,
                                "bidder": auto_user.username if auto_user else "Auto",
                                "amount": float(auto_bid.amount),
                                "timestamp": auto_bid.timestamp.isoformat() if auto_bid.timestamp else datetime.utcnow().isoformat(),
                                "is_auto": True,
                            })

                            # Notify outbid user
                            await manager.send_to_user(user_id, {
                                "type": "outbid",
                                "message": f"You were outbid! New price: {float(auto_bid.amount)}",
                                "auction_id": auction_id,
                                "new_amount": float(auto_bid.amount),
                            })

                    except Exception as e:
                        await db.rollback()
                        await websocket.send_text(json.dumps({"type": "error", "message": str(e)}))

            elif msg_type == "ping":
                await websocket.send_text(json.dumps({"type": "pong"}))

    except WebSocketDisconnect:
        await manager.disconnect(websocket, auction_id, user_id)
        await manager.broadcast_to_auction(auction_id, {
            "type": "user_left",
            "viewers": manager.get_room_size(auction_id),
        })
