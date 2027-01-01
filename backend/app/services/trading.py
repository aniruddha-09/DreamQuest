"""Trading system — player-to-player item and gold trading."""
import json
from backend.app.core.database import get_db
from backend.app.utils.logger import logger


async def create_trade_offer(
    from_user_id: int, from_character_id: int,
    to_user_id: int, to_character_id: int,
    offered_items: list, offered_gold: int,
    requested_items: list, requested_gold: int,
) -> dict:
    """Create a trade offer between two players."""
    async with get_db() as db:
        cursor = await db.execute(
            """INSERT INTO trade_offers
               (from_user_id, from_character_id, to_user_id, to_character_id,
                offered_items, offered_gold, requested_items, requested_gold, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending')""",
            (from_user_id, from_character_id, to_user_id, to_character_id,
             json.dumps(offered_items), offered_gold,
             json.dumps(requested_items), requested_gold),
        )
        trade_id = cursor.lastrowid
        await db.commit()
    return {"trade_id": trade_id, "status": "pending"}


async def accept_trade(trade_id: int, user_id: int) -> dict:
    """Accept a trade offer — execute the exchange."""
    async with get_db() as db:
        cursor = await db.execute("SELECT * FROM trade_offers WHERE id = ?", (trade_id,))
        trade = await cursor.fetchone()
        if not trade:
            raise ValueError("Trade not found")
        if trade["to_user_id"] != user_id:
            raise ValueError("Only the recipient can accept this trade")
        if trade["status"] != "pending":
            raise ValueError(f"Trade is already {trade['status']}")

        offered_items = json.loads(trade["offered_items"])
        requested_items = json.loads(trade["requested_items"])

        # Transfer gold
        if trade["offered_gold"] > 0:
            await db.execute(
                "UPDATE characters SET gold = gold - ? WHERE id = ?",
                (trade["offered_gold"], trade["from_character_id"]),
            )
            await db.execute(
                "UPDATE characters SET gold = gold + ? WHERE id = ?",
                (trade["offered_gold"], trade["to_character_id"]),
            )
        if trade["requested_gold"] > 0:
            await db.execute(
                "UPDATE characters SET gold = gold - ? WHERE id = ?",
                (trade["requested_gold"], trade["to_character_id"]),
            )
            await db.execute(
                "UPDATE characters SET gold = gold + ? WHERE id = ?",
                (trade["requested_gold"], trade["from_character_id"]),
            )

        # Transfer offered items (from -> to)
        for item_id in offered_items:
            await db.execute(
                "UPDATE inventory SET character_id = ? WHERE id = ? AND character_id = ?",
                (trade["to_character_id"], item_id, trade["from_character_id"]),
            )

        # Transfer requested items (to -> from)
        for item_id in requested_items:
            await db.execute(
                "UPDATE inventory SET character_id = ? WHERE id = ? AND character_id = ?",
                (trade["from_character_id"], item_id, trade["to_character_id"]),
            )

        await db.execute("UPDATE trade_offers SET status = 'accepted' WHERE id = ?", (trade_id,))
        await db.commit()

    return {"trade_id": trade_id, "status": "accepted", "executed": True}


async def decline_trade(trade_id: int, user_id: int) -> dict:
    async with get_db() as db:
        cursor = await db.execute("SELECT * FROM trade_offers WHERE id = ?", (trade_id,))
        trade = await cursor.fetchone()
        if not trade:
            raise ValueError("Trade not found")
        if trade["to_user_id"] != user_id:
            raise ValueError("Only the recipient can decline this trade")

        await db.execute("UPDATE trade_offers SET status = 'declined' WHERE id = ?", (trade_id,))
        await db.commit()
    return {"trade_id": trade_id, "status": "declined"}


async def cancel_trade(trade_id: int, user_id: int) -> dict:
    async with get_db() as db:
        cursor = await db.execute("SELECT * FROM trade_offers WHERE id = ?", (trade_id,))
        trade = await cursor.fetchone()
        if not trade:
            raise ValueError("Trade not found")
        if trade["from_user_id"] != user_id:
            raise ValueError("Only the sender can cancel this trade")

        await db.execute("UPDATE trade_offers SET status = 'cancelled' WHERE id = ?", (trade_id,))
        await db.commit()
    return {"trade_id": trade_id, "status": "cancelled"}


async def get_pending_trades(user_id: int) -> list:
    async with get_db() as db:
        cursor = await db.execute(
            """SELECT * FROM trade_offers
               WHERE (from_user_id = ? OR to_user_id = ?) AND status = 'pending'
               ORDER BY created_at DESC""",
            (user_id, user_id),
        )
        rows = await cursor.fetchall()
    trades = []
    for r in rows:
        t = dict(r)
        t["offered_items"] = json.loads(t["offered_items"])
        t["requested_items"] = json.loads(t["requested_items"])
        trades.append(t)
    return trades
