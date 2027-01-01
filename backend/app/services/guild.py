"""Guild system — create and manage guilds, guild bank, and shared progression."""
import json
from backend.app.core.database import get_db
from backend.app.utils.logger import logger


async def create_guild(user_id: int, name: str, description: str = "", emblem: str = "shield") -> dict:
    async with get_db() as db:
        # Check name uniqueness
        cursor = await db.execute("SELECT id FROM guilds WHERE name = ?", (name,))
        if await cursor.fetchone():
            raise ValueError(f"Guild name '{name}' is already taken")

        cursor = await db.execute(
            """INSERT INTO guilds (name, description, emblem, leader_user_id, gold_bank, level)
               VALUES (?, ?, ?, ?, 0, 1)""",
            (name, description, emblem, user_id),
        )
        guild_id = cursor.lastrowid
        await db.execute(
            """INSERT INTO guild_members (guild_id, user_id, role, contribution_xp, contribution_gold)
               VALUES (?, ?, 'leader', 0, 0)""",
            (guild_id, user_id),
        )
        await db.commit()
    return {"guild_id": guild_id, "name": name, "leader": user_id}


async def join_guild(guild_id: int, user_id: int) -> dict:
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT id FROM guild_members WHERE guild_id = ? AND user_id = ?",
            (guild_id, user_id),
        )
        if await cursor.fetchone():
            raise ValueError("Already a member of this guild")

        cursor = await db.execute("SELECT COUNT(*) as cnt FROM guild_members WHERE guild_id = ?", (guild_id,))
        row = await cursor.fetchone()
        if row["cnt"] >= 50:
            raise ValueError("Guild is full (max 50 members)")

        await db.execute(
            """INSERT INTO guild_members (guild_id, user_id, role, contribution_xp, contribution_gold)
               VALUES (?, ?, 'member', 0, 0)""",
            (guild_id, user_id),
        )
        await db.commit()
    return {"guild_id": guild_id, "user_id": user_id, "joined": True}


async def leave_guild(guild_id: int, user_id: int) -> dict:
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT role FROM guild_members WHERE guild_id = ? AND user_id = ?",
            (guild_id, user_id),
        )
        row = await cursor.fetchone()
        if not row:
            raise ValueError("Not a member of this guild")
        if row["role"] == "leader":
            raise ValueError("Leader cannot leave — transfer leadership or disband")

        await db.execute(
            "DELETE FROM guild_members WHERE guild_id = ? AND user_id = ?",
            (guild_id, user_id),
        )
        await db.commit()
    return {"guild_id": guild_id, "left": True}


async def get_guild(guild_id: int) -> dict | None:
    async with get_db() as db:
        cursor = await db.execute("SELECT * FROM guilds WHERE id = ?", (guild_id,))
        guild = await cursor.fetchone()
        if not guild:
            return None

        cursor = await db.execute(
            "SELECT * FROM guild_members WHERE guild_id = ?",
            (guild_id,),
        )
        members = [dict(r) for r in await cursor.fetchall()]
    return {**dict(guild), "members": members}


async def get_user_guild(user_id: int) -> dict | None:
    async with get_db() as db:
        cursor = await db.execute("SELECT guild_id FROM guild_members WHERE user_id = ?", (user_id,))
        row = await cursor.fetchone()
        if not row:
            return None
        return await get_guild(row["guild_id"])


async def contribute_gold(guild_id: int, user_id: int, amount: int) -> dict:
    async with get_db() as db:
        await db.execute(
            "UPDATE guilds SET gold_bank = gold_bank + ? WHERE id = ?",
            (amount, guild_id),
        )
        await db.execute(
            "UPDATE guild_members SET contribution_gold = contribution_gold + ? WHERE guild_id = ? AND user_id = ?",
            (amount, guild_id, user_id),
        )
        await db.commit()
    return {"contributed": amount, "guild_id": guild_id}


async def list_guilds(limit: int = 20) -> list:
    async with get_db() as db:
        cursor = await db.execute(
            """SELECT g.*, COUNT(gm.id) as member_count
               FROM guilds g LEFT JOIN guild_members gm ON g.id = gm.guild_id
               GROUP BY g.id ORDER BY g.level DESC, member_count DESC LIMIT ?""",
            (limit,),
        )
        rows = await cursor.fetchall()
    return [dict(r) for r in rows]


async def disband_guild(guild_id: int, user_id: int) -> dict:
    async with get_db() as db:
        cursor = await db.execute("SELECT leader_user_id FROM guilds WHERE id = ?", (guild_id,))
        row = await cursor.fetchone()
        if not row or row["leader_user_id"] != user_id:
            raise ValueError("Only the leader can disband the guild")

        await db.execute("DELETE FROM guild_members WHERE guild_id = ?", (guild_id,))
        await db.execute("DELETE FROM guilds WHERE id = ?", (guild_id,))
        await db.commit()
    return {"guild_id": guild_id, "disbanded": True}
