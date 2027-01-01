"""World map system — locations, fog of war, travel, and random encounters."""
import json
import random
from backend.app.core.database import get_db
from backend.app.utils.logger import logger


WORLD_MAPS = {
    "fantasy": {
        "name": "The Realm of Eldoria",
        "regions": [
            {"id": "village", "name": "Starting Village", "type": "safe", "x": 5, "y": 5,
             "description": "A peaceful hamlet at the crossroads", "connections": ["forest", "plains"]},
            {"id": "forest", "name": "Whispering Woods", "type": "wild", "x": 3, "y": 3,
             "description": "Ancient trees hide forgotten secrets", "connections": ["village", "ruins", "swamp"],
             "encounter_rate": 0.4, "level_range": [1, 5]},
            {"id": "plains", "name": "Golden Plains", "type": "wild", "x": 7, "y": 4,
             "description": "Vast grasslands stretching to the horizon", "connections": ["village", "mountain", "castle"],
             "encounter_rate": 0.3, "level_range": [1, 4]},
            {"id": "ruins", "name": "Ancient Ruins", "type": "dungeon", "x": 1, "y": 2,
             "description": "Crumbling temples of a forgotten civilization", "connections": ["forest"],
             "encounter_rate": 0.6, "level_range": [3, 7]},
            {"id": "swamp", "name": "Murkmire Swamp", "type": "hazard", "x": 2, "y": 5,
             "description": "Toxic bogs and sinister creatures", "connections": ["forest", "cave"],
             "encounter_rate": 0.5, "level_range": [4, 8], "hazard": "poison_swamp"},
            {"id": "mountain", "name": "Ironpeak Mountains", "type": "wild", "x": 9, "y": 2,
             "description": "Snow-capped peaks and hidden dwarven holds", "connections": ["plains", "cave", "peak"],
             "encounter_rate": 0.4, "level_range": [5, 9]},
            {"id": "cave", "name": "Crystal Caverns", "type": "dungeon", "x": 5, "y": 1,
             "description": "Glittering caves with dangerous denizens", "connections": ["mountain", "swamp"],
             "encounter_rate": 0.7, "level_range": [6, 10], "hazard": "ice_cavern"},
            {"id": "castle", "name": "Shadowkeep Castle", "type": "dungeon", "x": 9, "y": 6,
             "description": "A fortress corrupted by dark magic", "connections": ["plains", "peak"],
             "encounter_rate": 0.6, "level_range": [7, 12]},
            {"id": "peak", "name": "Dragon's Peak", "type": "boss", "x": 9, "y": 0,
             "description": "The lair of the Dragon Lord", "connections": ["mountain", "castle"],
             "encounter_rate": 1.0, "level_range": [10, 15], "boss": "dragon_lord"},
        ],
    },
    "sci-fi": {
        "name": "Sector Omega-7",
        "regions": [
            {"id": "station", "name": "Orbital Station", "type": "safe", "x": 5, "y": 5,
             "description": "A bustling space station", "connections": ["asteroid", "planet"]},
            {"id": "asteroid", "name": "Asteroid Belt", "type": "wild", "x": 3, "y": 3,
             "description": "Debris field with hidden mining ops", "connections": ["station", "derelict"],
             "encounter_rate": 0.4, "level_range": [1, 5]},
            {"id": "planet", "name": "Kepler-7b Surface", "type": "wild", "x": 7, "y": 4,
             "description": "An alien world with hostile fauna", "connections": ["station", "facility"],
             "encounter_rate": 0.3, "level_range": [1, 4]},
            {"id": "derelict", "name": "Ghost Ship Erebus", "type": "dungeon", "x": 1, "y": 2,
             "description": "An abandoned warship drifting in the void", "connections": ["asteroid"],
             "encounter_rate": 0.6, "level_range": [4, 8]},
            {"id": "facility", "name": "Research Lab Theta", "type": "dungeon", "x": 9, "y": 6,
             "description": "A black-site lab with escaped experiments", "connections": ["planet", "core"],
             "encounter_rate": 0.7, "level_range": [6, 10]},
            {"id": "core", "name": "TITAN-X Factory", "type": "boss", "x": 9, "y": 0,
             "description": "The warmachine's production facility", "connections": ["facility"],
             "encounter_rate": 1.0, "level_range": [10, 15], "boss": "mech_titan"},
        ],
    },
}

# Fallback for genres without a specific map
DEFAULT_MAP = WORLD_MAPS["fantasy"]

RANDOM_ENCOUNTERS = [
    {"name": "Bandit Ambush", "level_min": 1, "enemy_name": "Bandit", "enemy_hp_base": 25, "enemy_attack_base": 8},
    {"name": "Wild Beast", "level_min": 1, "enemy_name": "Dire Wolf", "enemy_hp_base": 30, "enemy_attack_base": 10},
    {"name": "Wandering Undead", "level_min": 3, "enemy_name": "Skeleton Warrior", "enemy_hp_base": 35, "enemy_attack_base": 12},
    {"name": "Rogue Mage", "level_min": 5, "enemy_name": "Dark Mage", "enemy_hp_base": 28, "enemy_attack_base": 15},
    {"name": "Troll", "level_min": 6, "enemy_name": "Cave Troll", "enemy_hp_base": 60, "enemy_attack_base": 14},
    {"name": "Drake", "level_min": 8, "enemy_name": "Young Drake", "enemy_hp_base": 70, "enemy_attack_base": 16},
    {"name": "Elite Golem", "level_min": 10, "enemy_name": "Stone Golem", "enemy_hp_base": 90, "enemy_attack_base": 18},
]


def get_world_map(genre: str) -> dict:
    return WORLD_MAPS.get(genre, DEFAULT_MAP)


async def get_explored_regions(session_id: int) -> list[str]:
    """Get list of explored region IDs for a session."""
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT key FROM world_state WHERE session_id = ? AND key LIKE 'explored_%'",
            (session_id,),
        )
        rows = await cursor.fetchall()
    return [r["key"].replace("explored_", "") for r in rows]


async def explore_region(session_id: int, region_id: str) -> dict:
    """Mark a region as explored (reveal fog of war)."""
    async with get_db() as db:
        await db.execute(
            """INSERT OR REPLACE INTO world_state (session_id, key, value)
               VALUES (?, ?, ?)""",
            (session_id, f"explored_{region_id}", json.dumps({"explored": True})),
        )
        await db.commit()
    return {"region": region_id, "explored": True}


async def travel_to(session_id: int, current_region: str, target_region: str, genre: str) -> dict:
    """Travel from current to target region. Returns travel result with possible encounter."""
    world = get_world_map(genre)
    regions_by_id = {r["id"]: r for r in world["regions"]}

    if current_region not in regions_by_id:
        raise ValueError(f"Unknown region: {current_region}")
    if target_region not in regions_by_id:
        raise ValueError(f"Unknown region: {target_region}")

    current = regions_by_id[current_region]
    if target_region not in current.get("connections", []):
        raise ValueError(f"Cannot travel from {current_region} to {target_region} — not connected")

    target = regions_by_id[target_region]

    # Explore the target
    await explore_region(session_id, target_region)

    result = {
        "from": current_region,
        "to": target_region,
        "region": target,
        "arrived": True,
        "encounter": None,
        "hazard": None,
    }

    # Check for random encounter
    enc_rate = target.get("encounter_rate", 0)
    if random.random() < enc_rate:
        level_range = target.get("level_range", [1, 5])
        suitable = [e for e in RANDOM_ENCOUNTERS if e["level_min"] <= level_range[1]]
        if suitable:
            enc = random.choice(suitable)
            scale = 1.0 + (level_range[0] - 1) * 0.15
            result["encounter"] = {
                "name": enc["name"],
                "enemy_name": enc["enemy_name"],
                "enemy_hp": int(enc["enemy_hp_base"] * scale),
                "enemy_attack": int(enc["enemy_attack_base"] * scale),
            }

    # Check for environmental hazard
    if target.get("hazard"):
        result["hazard"] = target["hazard"]

    # Check for boss
    if target.get("boss"):
        result["boss"] = target["boss"]

    return result


def get_map_data(genre: str, explored_regions: list[str]) -> dict:
    """Get full map with fog of war applied."""
    world = get_world_map(genre)
    regions = []
    for region in world["regions"]:
        r = dict(region)
        r["explored"] = region["id"] in explored_regions
        if not r["explored"]:
            r["name"] = "???"
            r["description"] = "Unexplored territory"
            r.pop("encounter_rate", None)
            r.pop("level_range", None)
            r.pop("hazard", None)
            r.pop("boss", None)
        regions.append(r)
    return {"name": world["name"], "regions": regions}
