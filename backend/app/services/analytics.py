"""Analytics and auto-scaling — track player behavior and adjust difficulty dynamically."""
import json
from backend.app.core.database import get_db
from backend.app.utils.logger import logger


async def log_event(session_id: int, user_id: int, event_type: str, event_data: dict = None):
    """Log a gameplay event for analytics."""
    async with get_db() as db:
        await db.execute(
            """INSERT INTO analytics_events (session_id, user_id, event_type, event_data)
               VALUES (?, ?, ?, ?)""",
            (session_id, user_id, event_type, json.dumps(event_data or {})),
        )
        await db.commit()


async def get_session_analytics(session_id: int) -> dict:
    """Get analytics summary for a session."""
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT event_type, COUNT(*) as cnt FROM analytics_events WHERE session_id = ? GROUP BY event_type",
            (session_id,),
        )
        event_counts = {r["event_type"]: r["cnt"] for r in await cursor.fetchall()}

        cursor = await db.execute(
            "SELECT COUNT(*) as cnt FROM narrative_entries WHERE session_id = ?",
            (session_id,),
        )
        narrative_count = (await cursor.fetchone())["cnt"]

        cursor = await db.execute(
            "SELECT COUNT(*) as cnt FROM combat_log WHERE session_id = ?",
            (session_id,),
        )
        combat_count = (await cursor.fetchone())["cnt"]

    return {
        "session_id": session_id,
        "total_events": sum(event_counts.values()),
        "event_counts": event_counts,
        "narrative_entries": narrative_count,
        "combat_actions": combat_count,
    }


async def get_user_analytics(user_id: int) -> dict:
    """Get analytics summary for a user across all sessions."""
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT COUNT(*) as cnt FROM game_sessions WHERE user_id = ?",
            (user_id,),
        )
        total_sessions = (await cursor.fetchone())["cnt"]

        cursor = await db.execute(
            "SELECT COUNT(*) as cnt FROM characters WHERE user_id = ?",
            (user_id,),
        )
        total_characters = (await cursor.fetchone())["cnt"]

        cursor = await db.execute(
            "SELECT COUNT(*) as cnt FROM achievements WHERE user_id = ?",
            (user_id,),
        )
        total_achievements = (await cursor.fetchone())["cnt"]

        cursor = await db.execute(
            """SELECT event_type, COUNT(*) as cnt
               FROM analytics_events WHERE user_id = ? GROUP BY event_type""",
            (user_id,),
        )
        event_counts = {r["event_type"]: r["cnt"] for r in await cursor.fetchall()}

        # Win/loss ratio
        cursor = await db.execute(
            """SELECT
                 SUM(CASE WHEN event_type = 'combat_victory' THEN 1 ELSE 0 END) as wins,
                 SUM(CASE WHEN event_type = 'combat_defeat' THEN 1 ELSE 0 END) as losses
               FROM analytics_events WHERE user_id = ?""",
            (user_id,),
        )
        wl = await cursor.fetchone()
        wins = wl["wins"] or 0
        losses = wl["losses"] or 0

    return {
        "user_id": user_id,
        "total_sessions": total_sessions,
        "total_characters": total_characters,
        "total_achievements": total_achievements,
        "event_counts": event_counts,
        "combat_wins": wins,
        "combat_losses": losses,
        "win_rate": round(wins / max(1, wins + losses) * 100, 1),
    }


async def calculate_difficulty_scale(session_id: int, user_id: int) -> float:
    """Auto-scale difficulty based on player performance. Returns a multiplier."""
    async with get_db() as db:
        # Recent combat performance (last 10 combats)
        cursor = await db.execute(
            """SELECT event_type FROM analytics_events
               WHERE user_id = ? AND event_type IN ('combat_victory', 'combat_defeat')
               ORDER BY created_at DESC LIMIT 10""",
            (user_id,),
        )
        recent = [r["event_type"] for r in await cursor.fetchall()]

    if len(recent) < 3:
        return 1.0  # Not enough data

    wins = recent.count("combat_victory")
    losses = recent.count("combat_defeat")
    total = len(recent)
    win_rate = wins / total

    # Scale: if winning too easily, make harder; if losing too much, ease up
    if win_rate >= 0.9:
        return 1.3  # Much harder
    elif win_rate >= 0.7:
        return 1.15  # Slightly harder
    elif win_rate <= 0.2:
        return 0.7  # Much easier
    elif win_rate <= 0.4:
        return 0.85  # Slightly easier
    return 1.0  # Balanced


async def export_character(character_id: int, user_id: int) -> dict:
    """Export a character's data for sharing/importing."""
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT * FROM characters WHERE id = ? AND user_id = ?",
            (character_id, user_id),
        )
        char = await cursor.fetchone()
        if not char:
            raise ValueError("Character not found")

        cursor = await db.execute(
            "SELECT * FROM inventory WHERE character_id = ?",
            (character_id,),
        )
        items = [dict(r) for r in await cursor.fetchall()]

        cursor = await db.execute(
            "SELECT * FROM achievements WHERE character_id = ?",
            (character_id,),
        )
        achievements = [dict(r) for r in await cursor.fetchall()]

    char_data = dict(char)
    # Remove internal IDs
    char_data.pop("id", None)
    char_data.pop("user_id", None)
    for item in items:
        item.pop("id", None)
        item.pop("character_id", None)
        item.pop("session_id", None)
    for ach in achievements:
        ach.pop("id", None)
        ach.pop("user_id", None)
        ach.pop("character_id", None)

    return {
        "version": "1.0",
        "character": char_data,
        "inventory": items,
        "achievements": achievements,
    }


async def import_character(user_id: int, export_data: dict) -> dict:
    """Import a character from exported data."""
    if export_data.get("version") != "1.0":
        raise ValueError("Unsupported export version")

    char = export_data["character"]
    async with get_db() as db:
        cursor = await db.execute(
            """INSERT INTO characters
               (user_id, name, race, char_class, level, experience, hp, max_hp, mp, max_mp,
                strength, dexterity, intelligence, wisdom, constitution, charisma, gold,
                backstory, personality, is_alive)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (user_id, char["name"] + " (Imported)", char["race"], char["char_class"],
             char.get("level", 1), char.get("experience", 0),
             char.get("hp", 20), char.get("max_hp", 20),
             char.get("mp", 10), char.get("max_mp", 10),
             char.get("strength", 10), char.get("dexterity", 10),
             char.get("intelligence", 10), char.get("wisdom", 10),
             char.get("constitution", 10), char.get("charisma", 10),
             char.get("gold", 0), char.get("backstory", ""),
             char.get("personality", ""), char.get("is_alive", 1)),
        )
        new_id = cursor.lastrowid
        await db.commit()

    return {"character_id": new_id, "name": char["name"] + " (Imported)", "imported": True}
