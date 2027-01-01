"""Side quest system — procedural and handcrafted quests with objectives and rewards."""
import json
import random
from backend.app.core.database import get_db
from backend.app.utils.logger import logger


QUEST_TEMPLATES = [
    {
        "key": "fetch_herb",
        "name": "The Healer's Request",
        "description": "A healer needs rare herbs from the wilderness",
        "type": "fetch",
        "objective": "Collect 3 Starbloom Herbs",
        "target_count": 3,
        "xp_reward": 80,
        "gold_reward": 40,
        "item_reward": {"name": "Health Potion", "type": "potion", "rarity": "common", "value": 25},
        "level_min": 1,
    },
    {
        "key": "kill_beasts",
        "name": "Beast Menace",
        "description": "Wild beasts threaten the village — thin the herd",
        "type": "kill",
        "objective": "Defeat 5 wild beasts",
        "target_count": 5,
        "xp_reward": 120,
        "gold_reward": 60,
        "item_reward": {"name": "Beast Fang", "type": "material", "rarity": "common", "value": 15},
        "level_min": 1,
    },
    {
        "key": "escort_merchant",
        "name": "Safe Passage",
        "description": "Escort a merchant through dangerous territory",
        "type": "escort",
        "objective": "Escort the merchant to the next town",
        "target_count": 1,
        "xp_reward": 150,
        "gold_reward": 100,
        "item_reward": None,
        "level_min": 3,
    },
    {
        "key": "explore_ruins",
        "name": "Lost Knowledge",
        "description": "An archaeologist wants you to explore ancient ruins",
        "type": "explore",
        "objective": "Explore the ruins and retrieve the artifact",
        "target_count": 1,
        "xp_reward": 200,
        "gold_reward": 80,
        "item_reward": {"name": "Ancient Relic", "type": "accessory", "rarity": "rare", "value": 150,
                        "stats_bonus": {"wisdom": 2}},
        "level_min": 5,
    },
    {
        "key": "bounty_hunt",
        "name": "Wanted: Dead or Alive",
        "description": "A bounty has been posted for a dangerous outlaw",
        "type": "kill",
        "objective": "Track down and defeat the outlaw",
        "target_count": 1,
        "xp_reward": 250,
        "gold_reward": 150,
        "item_reward": {"name": "Shadow Dagger", "type": "weapon", "rarity": "uncommon", "value": 80,
                        "stats_bonus": {"dexterity": 2}},
        "level_min": 5,
    },
    {
        "key": "gather_intel",
        "name": "Spy Network",
        "description": "Gather intelligence from informants across the region",
        "type": "fetch",
        "objective": "Meet with 3 informants",
        "target_count": 3,
        "xp_reward": 180,
        "gold_reward": 120,
        "item_reward": None,
        "level_min": 4,
    },
    {
        "key": "clear_dungeon",
        "name": "Dungeon Delve",
        "description": "Clear a dangerous dungeon and claim its treasure",
        "type": "kill",
        "objective": "Defeat 8 dungeon creatures",
        "target_count": 8,
        "xp_reward": 300,
        "gold_reward": 200,
        "item_reward": {"name": "Crystal Shard", "type": "material", "rarity": "uncommon", "value": 50},
        "level_min": 7,
    },
    {
        "key": "dragon_egg",
        "name": "Dragon's Egg",
        "description": "A collector will pay handsomely for a dragon egg",
        "type": "fetch",
        "objective": "Find and retrieve the dragon egg",
        "target_count": 1,
        "xp_reward": 400,
        "gold_reward": 300,
        "item_reward": {"name": "Fire Essence", "type": "material", "rarity": "rare", "value": 100},
        "level_min": 9,
    },
]


async def generate_side_quest(session_id: int, character_level: int) -> dict:
    """Generate a random side quest appropriate for the character's level."""
    available = [q for q in QUEST_TEMPLATES if q["level_min"] <= character_level]
    if not available:
        available = QUEST_TEMPLATES[:2]

    template = random.choice(available)
    quest_data = {
        "key": template["key"],
        "name": template["name"],
        "description": template["description"],
        "type": template["type"],
        "objective": template["objective"],
        "target_count": template["target_count"],
        "current_count": 0,
        "xp_reward": template["xp_reward"],
        "gold_reward": template["gold_reward"],
        "item_reward": template.get("item_reward"),
    }

    async with get_db() as db:
        cursor = await db.execute(
            """INSERT INTO side_quests (session_id, quest_key, name, description, quest_data, status)
               VALUES (?, ?, ?, ?, ?, 'active')""",
            (session_id, template["key"], template["name"], template["description"],
             json.dumps(quest_data)),
        )
        quest_id = cursor.lastrowid
        await db.commit()

    quest_data["id"] = quest_id
    return quest_data


async def get_active_quests(session_id: int) -> list:
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT * FROM side_quests WHERE session_id = ? AND status = 'active'",
            (session_id,),
        )
        rows = await cursor.fetchall()
    quests = []
    for row in rows:
        data = json.loads(row["quest_data"])
        data["id"] = row["id"]
        data["status"] = row["status"]
        quests.append(data)
    return quests


async def update_quest_progress(quest_id: int, increment: int = 1) -> dict:
    """Update quest progress and check for completion."""
    async with get_db() as db:
        cursor = await db.execute("SELECT * FROM side_quests WHERE id = ?", (quest_id,))
        row = await cursor.fetchone()
        if not row:
            raise ValueError("Quest not found")

        data = json.loads(row["quest_data"])
        data["current_count"] = min(data["current_count"] + increment, data["target_count"])

        completed = data["current_count"] >= data["target_count"]
        status = "completed" if completed else "active"

        await db.execute(
            "UPDATE side_quests SET quest_data = ?, status = ? WHERE id = ?",
            (json.dumps(data), status, quest_id),
        )
        await db.commit()

    data["id"] = quest_id
    data["status"] = status
    data["completed"] = completed
    return data


async def complete_quest(quest_id: int) -> dict:
    """Mark a quest as completed and return rewards."""
    async with get_db() as db:
        cursor = await db.execute("SELECT * FROM side_quests WHERE id = ?", (quest_id,))
        row = await cursor.fetchone()
        if not row:
            raise ValueError("Quest not found")

        data = json.loads(row["quest_data"])
        await db.execute("UPDATE side_quests SET status = 'completed' WHERE id = ?", (quest_id,))
        await db.commit()

    return {
        "quest_id": quest_id,
        "name": data["name"],
        "xp_reward": data["xp_reward"],
        "gold_reward": data["gold_reward"],
        "item_reward": data.get("item_reward"),
    }


async def abandon_quest(quest_id: int) -> dict:
    async with get_db() as db:
        await db.execute("UPDATE side_quests SET status = 'abandoned' WHERE id = ?", (quest_id,))
        await db.commit()
    return {"quest_id": quest_id, "abandoned": True}
