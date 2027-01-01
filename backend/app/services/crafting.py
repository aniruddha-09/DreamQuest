"""Crafting system — combine materials and loot into gear, potions, and upgrades."""
import json
import random
from backend.app.core.database import get_db
from backend.app.services.game_engine import add_item, get_inventory
from backend.app.utils.logger import logger


RECIPES = {
    # Potions
    "health_potion": {
        "name": "Health Potion",
        "type": "potion",
        "description": "Restores 30 HP",
        "rarity": "common",
        "value": 25,
        "stats_bonus": {},
        "ingredients": {"herb": 2, "water_flask": 1},
    },
    "mana_potion": {
        "name": "Mana Potion",
        "type": "potion",
        "description": "Restores 20 MP",
        "rarity": "common",
        "value": 30,
        "stats_bonus": {},
        "ingredients": {"crystal_shard": 1, "water_flask": 1},
    },
    "elixir_of_strength": {
        "name": "Elixir of Strength",
        "type": "potion",
        "description": "+3 STR for 5 rounds",
        "rarity": "uncommon",
        "value": 60,
        "stats_bonus": {"strength": 3},
        "ingredients": {"herb": 3, "beast_fang": 1, "water_flask": 1},
    },
    "antidote": {
        "name": "Antidote",
        "type": "potion",
        "description": "Cures poison",
        "rarity": "common",
        "value": 15,
        "stats_bonus": {},
        "ingredients": {"herb": 1, "mushroom": 1},
    },
    # Weapons
    "iron_sword": {
        "name": "Iron Sword",
        "type": "weapon",
        "description": "A solid iron blade — +2 STR",
        "rarity": "common",
        "value": 50,
        "stats_bonus": {"strength": 2},
        "ingredients": {"iron_ore": 3, "wood": 1},
    },
    "fire_staff": {
        "name": "Fire Staff",
        "type": "weapon",
        "description": "Staff imbued with flames — +3 INT",
        "rarity": "uncommon",
        "value": 80,
        "stats_bonus": {"intelligence": 3},
        "ingredients": {"wood": 2, "crystal_shard": 2, "fire_essence": 1},
    },
    "shadow_dagger": {
        "name": "Shadow Dagger",
        "type": "weapon",
        "description": "Dagger that strikes from the shadows — +3 DEX",
        "rarity": "rare",
        "value": 120,
        "stats_bonus": {"dexterity": 3},
        "ingredients": {"iron_ore": 2, "shadow_essence": 2, "beast_fang": 1},
    },
    # Armor
    "leather_armor": {
        "name": "Leather Armor",
        "type": "armor",
        "description": "Basic protection — +2 CON",
        "rarity": "common",
        "value": 40,
        "stats_bonus": {"constitution": 2},
        "ingredients": {"leather": 3, "iron_ore": 1},
    },
    "mage_robe": {
        "name": "Enchanted Robe",
        "type": "armor",
        "description": "Robe woven with magic — +2 INT, +1 WIS",
        "rarity": "uncommon",
        "value": 70,
        "stats_bonus": {"intelligence": 2, "wisdom": 1},
        "ingredients": {"silk": 2, "crystal_shard": 1, "enchanted_thread": 1},
    },
    "dragonscale_mail": {
        "name": "Dragonscale Mail",
        "type": "armor",
        "description": "Armor forged from dragon scales — +4 CON, +2 STR",
        "rarity": "epic",
        "value": 300,
        "stats_bonus": {"constitution": 4, "strength": 2},
        "ingredients": {"dragon_scale": 3, "iron_ore": 5, "fire_essence": 2},
    },
    # Accessories
    "amulet_of_wisdom": {
        "name": "Amulet of Wisdom",
        "type": "accessory",
        "description": "Ancient amulet — +3 WIS",
        "rarity": "rare",
        "value": 100,
        "stats_bonus": {"wisdom": 3},
        "ingredients": {"crystal_shard": 3, "gold_nugget": 1, "enchanted_thread": 1},
    },
    "ring_of_charisma": {
        "name": "Ring of Charisma",
        "type": "accessory",
        "description": "Enchanted ring — +3 CHA",
        "rarity": "rare",
        "value": 100,
        "stats_bonus": {"charisma": 3},
        "ingredients": {"gold_nugget": 2, "crystal_shard": 1},
    },
}

MATERIALS = [
    "herb", "water_flask", "crystal_shard", "iron_ore", "wood", "leather",
    "beast_fang", "fire_essence", "shadow_essence", "silk", "enchanted_thread",
    "mushroom", "gold_nugget", "dragon_scale",
]


def get_all_recipes() -> dict:
    """Return all recipes with ingredient lists."""
    return {k: {
        "name": v["name"], "type": v["type"], "description": v["description"],
        "rarity": v["rarity"], "value": v["value"], "ingredients": v["ingredients"],
    } for k, v in RECIPES.items()}


async def craft_item(session_id: int, character_id: int, recipe_key: str) -> dict:
    """Attempt to craft an item from a recipe using inventory materials."""
    if recipe_key not in RECIPES:
        raise ValueError(f"Unknown recipe: {recipe_key}")

    recipe = RECIPES[recipe_key]
    ingredients = recipe["ingredients"]

    async with get_db() as db:
        # Check all ingredients are available
        for mat_name, qty_needed in ingredients.items():
            cursor = await db.execute(
                "SELECT id, quantity FROM inventory WHERE character_id = ? AND item_name = ? AND item_type = 'material'",
                (character_id, mat_name),
            )
            row = await cursor.fetchone()
            if not row or row["quantity"] < qty_needed:
                have = row["quantity"] if row else 0
                raise ValueError(f"Need {qty_needed}x {mat_name}, have {have}")

        # Consume ingredients
        for mat_name, qty_needed in ingredients.items():
            cursor = await db.execute(
                "SELECT id, quantity FROM inventory WHERE character_id = ? AND item_name = ?",
                (character_id, mat_name),
            )
            row = await cursor.fetchone()
            new_qty = row["quantity"] - qty_needed
            if new_qty <= 0:
                await db.execute("DELETE FROM inventory WHERE id = ?", (row["id"],))
            else:
                await db.execute("UPDATE inventory SET quantity = ? WHERE id = ?", (new_qty, row["id"]))
        await db.commit()

    # Create the crafted item
    crafted = await add_item(
        session_id, character_id,
        recipe["name"], recipe["type"], recipe["description"],
        1, recipe["rarity"], recipe["value"], recipe["stats_bonus"],
    )

    # Random quality bonus
    quality_roll = random.random()
    quality = "normal"
    if quality_roll > 0.95:
        quality = "masterwork"
    elif quality_roll > 0.8:
        quality = "fine"

    return {"crafted": crafted, "quality": quality, "recipe": recipe_key}
