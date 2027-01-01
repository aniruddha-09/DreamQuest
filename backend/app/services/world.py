import json
from typing import Optional
from backend.app.core.database import get_db
from backend.app.utils.logger import logger


async def get_world_state(session_id: int, category: str = None) -> list:
    """Get all world state entries for a session."""
    async with get_db() as db:
        if category:
            cursor = await db.execute(
                "SELECT * FROM world_state WHERE session_id = ? AND category = ?",
                (session_id, category),
            )
        else:
            cursor = await db.execute(
                "SELECT * FROM world_state WHERE session_id = ?", (session_id,)
            )
        return [dict(r) for r in await cursor.fetchall()]


async def set_world_state(session_id: int, key: str, value: str, category: str = "general"):
    """Set or update a world state entry."""
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT id FROM world_state WHERE session_id = ? AND key = ?", (session_id, key)
        )
        existing = await cursor.fetchone()
        if existing:
            await db.execute(
                "UPDATE world_state SET value = ?, category = ? WHERE id = ?",
                (value, category, existing["id"]),
            )
        else:
            await db.execute(
                "INSERT INTO world_state (session_id, key, value, category) VALUES (?,?,?,?)",
                (session_id, key, value, category),
            )
        await db.commit()


async def delete_world_state(session_id: int, key: str):
    async with get_db() as db:
        await db.execute(
            "DELETE FROM world_state WHERE session_id = ? AND key = ?", (session_id, key)
        )
        await db.commit()


async def update_location(session_id: int, location: str):
    """Update the current location for a session."""
    async with get_db() as db:
        await db.execute(
            "UPDATE game_sessions SET current_location = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (location, session_id),
        )
        await db.commit()
    await set_world_state(session_id, "current_location", location, "location")


async def update_quest(session_id: int, quest: str):
    """Update the current quest for a session."""
    async with get_db() as db:
        await db.execute(
            "UPDATE game_sessions SET current_quest = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (quest, session_id),
        )
        await db.commit()
    await set_world_state(session_id, "current_quest", quest, "quest")


async def complete_quest(session_id: int, character_id: int, quest_name: str):
    """Mark a quest as completed."""
    async with get_db() as db:
        await db.execute(
            "UPDATE characters SET quests_completed = quests_completed + 1 WHERE id = ?",
            (character_id,),
        )
        await db.execute(
            "UPDATE game_sessions SET current_quest = '', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (session_id,),
        )
        await db.commit()
    await set_world_state(session_id, f"completed_quest_{quest_name}", "true", "quest_log")


async def add_npc(session_id: int, npc_name: str, npc_data: dict):
    """Track an NPC encountered in the world."""
    await set_world_state(session_id, f"npc_{npc_name}", json.dumps(npc_data), "npc")


async def get_npcs(session_id: int) -> list:
    """Get all NPCs for this session."""
    states = await get_world_state(session_id, "npc")
    npcs = []
    for s in states:
        try:
            data = json.loads(s["value"])
            data["key"] = s["key"]
            npcs.append(data)
        except json.JSONDecodeError:
            npcs.append({"name": s["key"].replace("npc_", ""), "info": s["value"]})
    return npcs


async def get_session_summary(session_id: int) -> dict:
    """Get a summary of the current world state."""
    async with get_db() as db:
        cursor = await db.execute("SELECT * FROM game_sessions WHERE id = ?", (session_id,))
        session = await cursor.fetchone()
        if not session:
            return {}

        cursor = await db.execute(
            "SELECT COUNT(*) as count FROM narrative_entries WHERE session_id = ?", (session_id,)
        )
        entry_count = (await cursor.fetchone())["count"]

        cursor = await db.execute(
            "SELECT COUNT(*) as count FROM combat_log WHERE session_id = ?", (session_id,)
        )
        combat_count = (await cursor.fetchone())["count"]

    world_states = await get_world_state(session_id)
    npcs = await get_npcs(session_id)

    return {
        "session": dict(session),
        "narrative_entries": entry_count,
        "combat_actions": combat_count,
        "world_states": len(world_states),
        "npcs_met": len(npcs),
        "npc_names": [n.get("name", n.get("key", "")) for n in npcs],
    }
