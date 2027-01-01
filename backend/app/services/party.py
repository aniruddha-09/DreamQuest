"""Party system — form groups of 2-4 players for cooperative adventures."""
import json
from backend.app.core.database import get_db
from backend.app.utils.logger import logger


async def create_party(leader_user_id: int, leader_character_id: int, session_id: int) -> dict:
    """Create a new party with the given user as leader."""
    async with get_db() as db:
        cursor = await db.execute(
            """INSERT INTO parties (leader_user_id, leader_character_id, session_id, max_size)
               VALUES (?, ?, ?, 4)""",
            (leader_user_id, leader_character_id, session_id),
        )
        party_id = cursor.lastrowid
        await db.execute(
            """INSERT INTO party_members (party_id, user_id, character_id, role, is_active)
               VALUES (?, ?, ?, 'leader', 1)""",
            (party_id, leader_user_id, leader_character_id),
        )
        await db.commit()
    return {"party_id": party_id, "leader_user_id": leader_user_id, "max_size": 4}


async def join_party(party_id: int, user_id: int, character_id: int) -> dict:
    """Join an existing party."""
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT COUNT(*) as cnt FROM party_members WHERE party_id = ? AND is_active = 1",
            (party_id,),
        )
        row = await cursor.fetchone()
        if row["cnt"] >= 4:
            raise ValueError("Party is full (max 4 members)")

        cursor = await db.execute(
            "SELECT id FROM party_members WHERE party_id = ? AND user_id = ? AND is_active = 1",
            (party_id, user_id),
        )
        if await cursor.fetchone():
            raise ValueError("Already in this party")

        await db.execute(
            """INSERT INTO party_members (party_id, user_id, character_id, role, is_active)
               VALUES (?, ?, ?, 'member', 1)""",
            (party_id, user_id, character_id),
        )
        await db.commit()
    return {"party_id": party_id, "user_id": user_id, "joined": True}


async def leave_party(party_id: int, user_id: int) -> dict:
    async with get_db() as db:
        await db.execute(
            "UPDATE party_members SET is_active = 0 WHERE party_id = ? AND user_id = ?",
            (party_id, user_id),
        )
        await db.commit()
    return {"party_id": party_id, "user_id": user_id, "left": True}


async def get_party(party_id: int) -> dict | None:
    async with get_db() as db:
        cursor = await db.execute("SELECT * FROM parties WHERE id = ?", (party_id,))
        party = await cursor.fetchone()
        if not party:
            return None

        cursor = await db.execute(
            """SELECT pm.*, c.name as character_name, c.race, c.char_class, c.level,
                      c.hp, c.max_hp, c.mp, c.max_mp
               FROM party_members pm
               JOIN characters c ON c.id = pm.character_id
               WHERE pm.party_id = ? AND pm.is_active = 1""",
            (party_id,),
        )
        members = [dict(row) for row in await cursor.fetchall()]

    return {"id": party["id"], "leader_user_id": party["leader_user_id"],
            "session_id": party["session_id"], "max_size": party["max_size"],
            "members": members}


async def get_party_for_session(session_id: int) -> dict | None:
    async with get_db() as db:
        cursor = await db.execute("SELECT id FROM parties WHERE session_id = ?", (session_id,))
        row = await cursor.fetchone()
        if not row:
            return None
        return await get_party(row["id"])


async def disband_party(party_id: int) -> dict:
    async with get_db() as db:
        await db.execute("UPDATE party_members SET is_active = 0 WHERE party_id = ?", (party_id,))
        await db.execute("DELETE FROM parties WHERE id = ?", (party_id,))
        await db.commit()
    return {"party_id": party_id, "disbanded": True}
