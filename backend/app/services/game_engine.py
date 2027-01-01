import json
import aiosqlite
from typing import Optional
from backend.app.core.config import settings
from backend.app.core.database import get_db
from backend.app.utils.dice import (
    stat_roll, RACES, CLASSES, GENRES, DIFFICULTIES,
    calculate_stat_modifier, skill_check, combat_roll
)
from backend.app.utils.logger import logger


async def create_character(user_id: int, name: str, race: str, char_class: str, backstory: str = "", personality: str = "") -> dict:
    """Create a new character with rolled stats and race/class bonuses."""
    if race not in RACES:
        raise ValueError(f"Unknown race: {race}. Choose from: {list(RACES.keys())}")
    if char_class not in CLASSES:
        raise ValueError(f"Unknown class: {char_class}. Choose from: {list(CLASSES.keys())}")

    async with get_db() as db:
        cursor = await db.execute("SELECT COUNT(*) FROM characters WHERE user_id = ?", (user_id,))
        row = await cursor.fetchone()
        if row[0] >= settings.max_characters_per_user:
            raise ValueError(f"Max {settings.max_characters_per_user} characters per user")

        # Roll base stats (4d6 drop lowest)
        base_stats = {s: stat_roll() for s in ["str", "dex", "int", "wis", "con", "cha"]}
        bonuses = RACES[race]
        stats = {
            "str": base_stats["str"] + bonuses.get("str", 0),
            "dex": base_stats["dex"] + bonuses.get("dex", 0),
            "int": base_stats["int"] + bonuses.get("int", 0),
            "wis": base_stats["wis"] + bonuses.get("wis", 0),
            "con": base_stats["con"] + bonuses.get("con", 0),
            "cha": base_stats["cha"] + bonuses.get("cha", 0),
        }

        class_data = CLASSES[char_class]
        con_mod = calculate_stat_modifier(stats["con"])
        hp = class_data["hp"] + con_mod
        mp = class_data["mp"] + calculate_stat_modifier(stats["int"])

        await db.execute(
            """INSERT INTO characters (user_id, name, race, char_class, level, experience,
               hp, max_hp, mp, max_mp, strength, dexterity, intelligence, wisdom, constitution, charisma,
               gold, backstory, personality) VALUES (?,?,?,?,1,0,?,?,?,?,?,?,?,?,?,?,50,?,?)""",
            (user_id, name, race, char_class, max(1, hp), max(1, hp), max(0, mp), max(0, mp),
             stats["str"], stats["dex"], stats["int"], stats["wis"], stats["con"], stats["cha"],
             backstory, personality),
        )
        await db.commit()
        char_id = cursor.lastrowid

        cursor = await db.execute("SELECT * FROM characters WHERE id = ?", (char_id,))
        return dict(await cursor.fetchone())


async def get_character(char_id: int, user_id: int) -> Optional[dict]:
    async with get_db() as db:
        cursor = await db.execute("SELECT * FROM characters WHERE id = ? AND user_id = ?", (char_id, user_id))
        row = await cursor.fetchone()
        return dict(row) if row else None


async def list_characters(user_id: int) -> list:
    async with get_db() as db:
        cursor = await db.execute("SELECT * FROM characters WHERE user_id = ? ORDER BY id DESC", (user_id,))
        return [dict(r) for r in await cursor.fetchall()]


async def delete_character(char_id: int, user_id: int) -> bool:
    async with get_db() as db:
        cursor = await db.execute("DELETE FROM characters WHERE id = ? AND user_id = ?", (char_id, user_id))
        await db.commit()
        return cursor.rowcount > 0


async def update_character_stats(char_id: int, updates: dict):
    """Update character stats in the database."""
    async with get_db() as db:
        set_clauses = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [char_id]
        await db.execute(f"UPDATE characters SET {set_clauses} WHERE id = ?", values)
        await db.commit()


async def apply_damage(char_id: int, damage: int) -> dict:
    """Apply damage to a character, return updated state."""
    async with get_db() as db:
        cursor = await db.execute("SELECT hp, alive FROM characters WHERE id = ?", (char_id,))
        row = await cursor.fetchone()
        if not row:
            raise ValueError("Character not found")

        new_hp = max(0, row["hp"] - damage)
        alive = new_hp > 0
        await db.execute("UPDATE characters SET hp = ?, alive = ? WHERE id = ?", (new_hp, alive, char_id))
        await db.commit()
        return {"hp": new_hp, "alive": alive, "damage_taken": damage}


async def heal_character(char_id: int, amount: int) -> dict:
    async with get_db() as db:
        cursor = await db.execute("SELECT hp, max_hp FROM characters WHERE id = ?", (char_id,))
        row = await cursor.fetchone()
        new_hp = min(row["max_hp"], row["hp"] + amount)
        await db.execute("UPDATE characters SET hp = ? WHERE id = ?", (new_hp, char_id))
        await db.commit()
        return {"hp": new_hp, "healed": new_hp - row["hp"]}


async def gain_experience(char_id: int, xp: int) -> dict:
    """Award XP and handle level-ups."""
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT level, experience, max_hp, max_mp, constitution, intelligence FROM characters WHERE id = ?",
            (char_id,),
        )
        row = await cursor.fetchone()
        new_xp = row["experience"] + xp
        level = row["level"]
        leveled_up = False

        xp_threshold = level * 100
        while new_xp >= xp_threshold:
            new_xp -= xp_threshold
            level += 1
            leveled_up = True
            xp_threshold = level * 100

        updates = {"experience": new_xp, "level": level}
        if leveled_up:
            con_mod = calculate_stat_modifier(row["constitution"])
            int_mod = calculate_stat_modifier(row["intelligence"])
            hp_gain = max(1, 6 + con_mod)
            mp_gain = max(0, 3 + int_mod)
            updates["max_hp"] = row["max_hp"] + hp_gain
            updates["max_mp"] = row["max_mp"] + mp_gain
            updates["hp"] = updates["max_hp"]  # Full heal on level up
            updates["mp"] = updates["max_mp"]

        await update_character_stats(char_id, updates)
        return {"xp_gained": xp, "total_xp": new_xp, "level": level, "leveled_up": leveled_up}


async def add_gold(char_id: int, amount: int):
    async with get_db() as db:
        await db.execute("UPDATE characters SET gold = gold + ? WHERE id = ?", (amount, char_id))
        await db.commit()


# -- Session management --

async def create_session(user_id: int, character_id: int, genre: str, difficulty: str, world_setting: str, title: str) -> dict:
    if genre not in GENRES:
        raise ValueError(f"Unknown genre. Choose from: {GENRES}")
    if difficulty not in DIFFICULTIES:
        raise ValueError(f"Unknown difficulty. Choose from: {DIFFICULTIES}")

    char = await get_character(character_id, user_id)
    if not char:
        raise ValueError("Character not found")
    if not char["alive"]:
        raise ValueError("Cannot start adventure with a dead character")

    async with get_db() as db:
        cursor = await db.execute(
            "SELECT COUNT(*) FROM game_sessions WHERE user_id = ? AND status = 'active'", (user_id,)
        )
        row = await cursor.fetchone()
        if row[0] >= settings.max_active_sessions:
            raise ValueError(f"Max {settings.max_active_sessions} active sessions")

        cursor = await db.execute(
            """INSERT INTO game_sessions (user_id, character_id, title, genre, difficulty, world_setting,
               current_location, current_quest, turn_count, status) VALUES (?,?,?,?,?,?,'Starting Area','',0,'active')""",
            (user_id, character_id, title, genre, difficulty, world_setting),
        )
        await db.commit()
        session_id = cursor.lastrowid
        cursor = await db.execute("SELECT * FROM game_sessions WHERE id = ?", (session_id,))
        return dict(await cursor.fetchone())


async def get_session(session_id: int, user_id: int) -> Optional[dict]:
    async with get_db() as db:
        cursor = await db.execute("SELECT * FROM game_sessions WHERE id = ? AND user_id = ?", (session_id, user_id))
        row = await cursor.fetchone()
        return dict(row) if row else None


async def list_sessions(user_id: int, status: str = None) -> list:
    async with get_db() as db:
        if status:
            cursor = await db.execute(
                "SELECT * FROM game_sessions WHERE user_id = ? AND status = ? ORDER BY updated_at DESC", (user_id, status)
            )
        else:
            cursor = await db.execute(
                "SELECT * FROM game_sessions WHERE user_id = ? ORDER BY updated_at DESC", (user_id,)
            )
        return [dict(r) for r in await cursor.fetchall()]


async def end_session(session_id: int, user_id: int, cause: str = "completed") -> bool:
    async with get_db() as db:
        cursor = await db.execute(
            "UPDATE game_sessions SET status = ? WHERE id = ? AND user_id = ? AND status = 'active'",
            (cause, session_id, user_id),
        )
        await db.commit()
        return cursor.rowcount > 0


# -- Inventory --

async def add_item(session_id: int, character_id: int, item_name: str, item_type: str,
                   description: str, quantity: int = 1, rarity: str = "common",
                   value: int = 0, stats_bonus: dict = None) -> dict:
    async with get_db() as db:
        # Check slot limit
        cursor = await db.execute(
            "SELECT COUNT(*) FROM inventory WHERE session_id = ? AND character_id = ?",
            (session_id, character_id),
        )
        row = await cursor.fetchone()
        if row[0] >= settings.max_inventory_slots:
            raise ValueError("Inventory full")

        # Stack if same item exists
        cursor = await db.execute(
            "SELECT id, quantity FROM inventory WHERE session_id = ? AND character_id = ? AND item_name = ?",
            (session_id, character_id, item_name),
        )
        existing = await cursor.fetchone()
        if existing:
            await db.execute(
                "UPDATE inventory SET quantity = quantity + ? WHERE id = ?", (quantity, existing["id"])
            )
            await db.commit()
            cursor = await db.execute("SELECT * FROM inventory WHERE id = ?", (existing["id"],))
        else:
            cursor = await db.execute(
                """INSERT INTO inventory (session_id, character_id, item_name, item_type, description,
                   quantity, equipped, stats_bonus, rarity, value)
                   VALUES (?,?,?,?,?,?,0,?,?,?)""",
                (session_id, character_id, item_name, item_type, description,
                 quantity, json.dumps(stats_bonus or {}), rarity, value),
            )
            await db.commit()
            cursor = await db.execute("SELECT * FROM inventory WHERE id = ?", (cursor.lastrowid,))

        row = await cursor.fetchone()
        result = dict(row)
        result["stats_bonus"] = json.loads(result["stats_bonus"]) if isinstance(result["stats_bonus"], str) else result["stats_bonus"]
        return result


async def get_inventory(session_id: int, character_id: int) -> list:
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT * FROM inventory WHERE session_id = ? AND character_id = ? ORDER BY item_type, item_name",
            (session_id, character_id),
        )
        items = []
        for r in await cursor.fetchall():
            item = dict(r)
            item["stats_bonus"] = json.loads(item["stats_bonus"]) if isinstance(item["stats_bonus"], str) else item["stats_bonus"]
            items.append(item)
        return items


async def use_item(item_id: int, character_id: int) -> dict:
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT * FROM inventory WHERE id = ? AND character_id = ?", (item_id, character_id)
        )
        item = await cursor.fetchone()
        if not item:
            raise ValueError("Item not found")

        result = {"item": item["item_name"], "effect": "used"}

        # Consumable: reduce quantity
        if item["item_type"] in ("potion", "scroll", "food"):
            if item["quantity"] <= 1:
                await db.execute("DELETE FROM inventory WHERE id = ?", (item_id,))
            else:
                await db.execute("UPDATE inventory SET quantity = quantity - 1 WHERE id = ?", (item_id,))

            # Apply healing effect for potions
            if item["item_type"] == "potion":
                heal_amount = item["value"] or 20
                heal_result = await heal_character(character_id, heal_amount)
                result["healed"] = heal_result["healed"]
        elif item["item_type"] in ("weapon", "armor", "accessory"):
            # Toggle equipped
            new_equipped = 0 if item["equipped"] else 1
            await db.execute("UPDATE inventory SET equipped = ? WHERE id = ?", (new_equipped, item_id))
            result["effect"] = "equipped" if new_equipped else "unequipped"

        await db.commit()
        return result


# -- Achievements --

async def grant_achievement(user_id: int, character_id: int, name: str, description: str, icon: str = "🏆"):
    async with get_db() as db:
        # Check if already has it
        cursor = await db.execute(
            "SELECT id FROM achievements WHERE user_id = ? AND character_id = ? AND name = ?",
            (user_id, character_id, name),
        )
        if await cursor.fetchone():
            return None
        await db.execute(
            "INSERT INTO achievements (user_id, character_id, name, description, icon) VALUES (?,?,?,?,?)",
            (user_id, character_id, name, description, icon),
        )
        await db.commit()
        return {"name": name, "description": description, "icon": icon}


async def get_achievements(user_id: int, character_id: int = None) -> list:
    async with get_db() as db:
        if character_id:
            cursor = await db.execute(
                "SELECT * FROM achievements WHERE user_id = ? AND character_id = ? ORDER BY earned_at DESC",
                (user_id, character_id),
            )
        else:
            cursor = await db.execute(
                "SELECT * FROM achievements WHERE user_id = ? ORDER BY earned_at DESC", (user_id,)
            )
        return [dict(r) for r in await cursor.fetchall()]


# -- Leaderboard --

async def add_to_leaderboard(user_id: int, character_name: str, username: str, score: int,
                             level: int, quests_completed: int, kills: int, cause_of_death: str = ""):
    async with get_db() as db:
        await db.execute(
            """INSERT INTO leaderboard (user_id, character_name, username, score, level,
               quests_completed, kills, cause_of_death) VALUES (?,?,?,?,?,?,?,?)""",
            (user_id, character_name, username, score, level, quests_completed, kills, cause_of_death),
        )
        await db.commit()


async def get_leaderboard(limit: int = 20) -> list:
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT * FROM leaderboard ORDER BY score DESC LIMIT ?", (limit,)
        )
        return [dict(r) for r in await cursor.fetchall()]
