"""Skill tree system — each class has a branching skill tree with unlockable abilities."""
import json
from backend.app.core.database import get_db
from backend.app.utils.logger import logger


# Skill trees per class — each tier unlocks at certain levels
SKILL_TREES = {
    "Warrior": {
        "power_strike": {"name": "Power Strike", "tier": 1, "level_req": 1, "mp_cost": 0, "damage_bonus": 3, "description": "A devastating melee blow", "type": "active"},
        "shield_bash": {"name": "Shield Bash", "tier": 1, "level_req": 1, "mp_cost": 2, "damage_bonus": 2, "description": "Bash with shield, chance to stun", "type": "active", "effect": "stun"},
        "battle_cry": {"name": "Battle Cry", "tier": 1, "level_req": 1, "mp_cost": 3, "description": "Boost party STR for 3 rounds", "type": "buff", "stat": "strength", "bonus": 3, "duration": 3},
        "cleave": {"name": "Cleave", "tier": 2, "level_req": 3, "mp_cost": 4, "damage_bonus": 5, "description": "Strike all enemies in range", "type": "active", "aoe": True},
        "iron_will": {"name": "Iron Will", "tier": 2, "level_req": 4, "mp_cost": 0, "description": "Passive: +2 CON, resist stun", "type": "passive", "stat": "constitution", "bonus": 2},
        "berserker_rage": {"name": "Berserker Rage", "tier": 3, "level_req": 6, "mp_cost": 5, "description": "+50% damage but -25% defense for 3 rounds", "type": "buff", "duration": 3},
        "whirlwind": {"name": "Whirlwind", "tier": 3, "level_req": 8, "mp_cost": 8, "damage_bonus": 8, "description": "Massive AoE attack hitting all enemies", "type": "active", "aoe": True},
    },
    "Mage": {
        "fireball": {"name": "Fireball", "tier": 1, "level_req": 1, "mp_cost": 5, "damage_bonus": 6, "description": "Hurl a ball of fire", "type": "active", "element": "fire"},
        "ice_shield": {"name": "Ice Shield", "tier": 1, "level_req": 1, "mp_cost": 4, "description": "Shield that absorbs damage", "type": "buff", "shield": 15, "duration": 3},
        "arcane_missile": {"name": "Arcane Missile", "tier": 1, "level_req": 1, "mp_cost": 3, "damage_bonus": 4, "description": "Homing arcane projectile", "type": "active"},
        "chain_lightning": {"name": "Chain Lightning", "tier": 2, "level_req": 3, "mp_cost": 7, "damage_bonus": 5, "description": "Lightning that chains between enemies", "type": "active", "aoe": True, "element": "lightning"},
        "mana_surge": {"name": "Mana Surge", "tier": 2, "level_req": 4, "mp_cost": 0, "description": "Passive: +3 max MP per level", "type": "passive"},
        "meteor_storm": {"name": "Meteor Storm", "tier": 3, "level_req": 7, "mp_cost": 12, "damage_bonus": 15, "description": "Rain meteors from the sky", "type": "active", "aoe": True, "element": "fire"},
        "time_stop": {"name": "Time Stop", "tier": 3, "level_req": 9, "mp_cost": 10, "description": "Freeze time — 2 free actions", "type": "special"},
    },
    "Rogue": {
        "backstab": {"name": "Backstab", "tier": 1, "level_req": 1, "mp_cost": 2, "damage_bonus": 5, "description": "Strike from the shadows for bonus damage", "type": "active"},
        "stealth": {"name": "Stealth", "tier": 1, "level_req": 1, "mp_cost": 3, "description": "Become invisible for 2 rounds", "type": "buff", "duration": 2},
        "lockpick": {"name": "Lockpick", "tier": 1, "level_req": 1, "mp_cost": 0, "description": "Open locks with DEX check bonus", "type": "utility"},
        "poison_blade": {"name": "Poison Blade", "tier": 2, "level_req": 3, "mp_cost": 4, "description": "Coat weapon in poison — DoT 3 rounds", "type": "active", "effect": "poison", "duration": 3},
        "evasion": {"name": "Evasion", "tier": 2, "level_req": 5, "mp_cost": 0, "description": "Passive: +3 DEX, dodge chance", "type": "passive", "stat": "dexterity", "bonus": 3},
        "assassinate": {"name": "Assassinate", "tier": 3, "level_req": 7, "mp_cost": 8, "damage_bonus": 12, "description": "Massive single-target damage from stealth", "type": "active"},
        "shadow_step": {"name": "Shadow Step", "tier": 3, "level_req": 9, "mp_cost": 6, "description": "Teleport behind any enemy", "type": "utility"},
    },
    "Cleric": {
        "heal": {"name": "Heal", "tier": 1, "level_req": 1, "mp_cost": 4, "description": "Restore HP to self or ally", "type": "heal", "heal_amount": 20},
        "smite": {"name": "Smite", "tier": 1, "level_req": 1, "mp_cost": 3, "damage_bonus": 4, "description": "Holy damage to undead/evil", "type": "active", "element": "holy"},
        "bless": {"name": "Bless", "tier": 1, "level_req": 1, "mp_cost": 5, "description": "Boost party stats for 3 rounds", "type": "buff", "duration": 3},
        "divine_shield": {"name": "Divine Shield", "tier": 2, "level_req": 3, "mp_cost": 6, "description": "Shield absorbing damage for all allies", "type": "buff", "shield": 20},
        "resurrect": {"name": "Resurrect", "tier": 2, "level_req": 5, "mp_cost": 10, "description": "Revive fallen party member at 50% HP", "type": "special"},
        "holy_nova": {"name": "Holy Nova", "tier": 3, "level_req": 7, "mp_cost": 8, "damage_bonus": 6, "description": "AoE holy damage + party heal", "type": "active", "aoe": True, "element": "holy"},
        "divine_intervention": {"name": "Divine Intervention", "tier": 3, "level_req": 9, "mp_cost": 15, "description": "Prevent party wipe — once per session", "type": "special"},
    },
    "Ranger": {
        "arrow_volley": {"name": "Arrow Volley", "tier": 1, "level_req": 1, "mp_cost": 3, "damage_bonus": 4, "description": "Fire multiple arrows", "type": "active"},
        "track": {"name": "Track", "tier": 1, "level_req": 1, "mp_cost": 1, "description": "Track enemies and find hidden paths", "type": "utility"},
        "animal_bond": {"name": "Animal Bond", "tier": 1, "level_req": 1, "mp_cost": 4, "description": "Summon animal companion to fight", "type": "summon"},
        "rain_of_arrows": {"name": "Rain of Arrows", "tier": 2, "level_req": 3, "mp_cost": 6, "damage_bonus": 5, "description": "AoE arrow barrage", "type": "active", "aoe": True},
        "nature_ward": {"name": "Nature Ward", "tier": 2, "level_req": 5, "mp_cost": 0, "description": "Passive: immune to poison, +2 WIS", "type": "passive", "stat": "wisdom", "bonus": 2},
        "eagle_eye": {"name": "Eagle Eye", "tier": 3, "level_req": 7, "mp_cost": 5, "damage_bonus": 10, "description": "Guaranteed critical hit on single target", "type": "active"},
        "pack_leader": {"name": "Pack Leader", "tier": 3, "level_req": 9, "mp_cost": 8, "description": "Summon wolf pack — 3 animal allies", "type": "summon"},
    },
    "Bard": {
        "inspire": {"name": "Inspire", "tier": 1, "level_req": 1, "mp_cost": 3, "description": "Boost party attack for 3 rounds", "type": "buff", "duration": 3},
        "charm": {"name": "Charm", "tier": 1, "level_req": 1, "mp_cost": 4, "description": "Charm an enemy to skip a turn", "type": "active", "effect": "charm"},
        "lullaby": {"name": "Lullaby", "tier": 1, "level_req": 1, "mp_cost": 3, "description": "Put enemy to sleep for 2 rounds", "type": "active", "effect": "sleep", "duration": 2},
        "discordant_note": {"name": "Discordant Note", "tier": 2, "level_req": 3, "mp_cost": 5, "damage_bonus": 6, "description": "Sonic damage + confusion", "type": "active", "effect": "confuse"},
        "healing_melody": {"name": "Healing Melody", "tier": 2, "level_req": 5, "mp_cost": 6, "description": "Heal all party members", "type": "heal", "heal_amount": 15, "aoe": True},
        "war_song": {"name": "War Song", "tier": 3, "level_req": 7, "mp_cost": 8, "description": "Major buff to all party stats", "type": "buff", "duration": 5},
        "requiem": {"name": "Requiem", "tier": 3, "level_req": 9, "mp_cost": 12, "damage_bonus": 10, "description": "Massive sonic AoE — chance of instant kill", "type": "active", "aoe": True},
    },
    "Necromancer": {
        "raise_dead": {"name": "Raise Dead", "tier": 1, "level_req": 1, "mp_cost": 5, "description": "Summon undead minion to fight", "type": "summon"},
        "life_drain": {"name": "Life Drain", "tier": 1, "level_req": 1, "mp_cost": 4, "damage_bonus": 4, "description": "Drain enemy HP — heal self", "type": "active", "drain": True},
        "shadow_bolt": {"name": "Shadow Bolt", "tier": 1, "level_req": 1, "mp_cost": 3, "damage_bonus": 5, "description": "Dark energy projectile", "type": "active", "element": "shadow"},
        "bone_armor": {"name": "Bone Armor", "tier": 2, "level_req": 3, "mp_cost": 5, "description": "Shield of bones absorbing damage", "type": "buff", "shield": 20, "duration": 3},
        "plague": {"name": "Plague", "tier": 2, "level_req": 5, "mp_cost": 7, "description": "AoE poison DoT on all enemies", "type": "active", "effect": "poison", "aoe": True, "duration": 3},
        "army_of_dead": {"name": "Army of the Dead", "tier": 3, "level_req": 7, "mp_cost": 10, "description": "Summon skeleton army — 5 minions", "type": "summon"},
        "death_coil": {"name": "Death Coil", "tier": 3, "level_req": 9, "mp_cost": 14, "damage_bonus": 18, "description": "Massive necrotic damage + full self heal", "type": "active", "drain": True},
    },
    "Paladin": {
        "lay_on_hands": {"name": "Lay on Hands", "tier": 1, "level_req": 1, "mp_cost": 5, "description": "Powerful single-target heal", "type": "heal", "heal_amount": 30},
        "holy_strike": {"name": "Holy Strike", "tier": 1, "level_req": 1, "mp_cost": 3, "damage_bonus": 4, "description": "Melee attack with holy power", "type": "active", "element": "holy"},
        "aura_of_protection": {"name": "Aura of Protection", "tier": 1, "level_req": 1, "mp_cost": 4, "description": "Boost party defense for 3 rounds", "type": "buff", "duration": 3},
        "consecrate": {"name": "Consecrate", "tier": 2, "level_req": 3, "mp_cost": 6, "damage_bonus": 4, "description": "AoE holy ground — damages enemies each round", "type": "active", "aoe": True, "element": "holy"},
        "divine_armor": {"name": "Divine Armor", "tier": 2, "level_req": 5, "mp_cost": 0, "description": "Passive: +3 CON, holy resistance", "type": "passive", "stat": "constitution", "bonus": 3},
        "judgment": {"name": "Judgment", "tier": 3, "level_req": 7, "mp_cost": 10, "damage_bonus": 14, "description": "Massive holy damage to single target", "type": "active", "element": "holy"},
        "guardian_angel": {"name": "Guardian Angel", "tier": 3, "level_req": 9, "mp_cost": 12, "description": "Prevent death once — auto-revive at 50% HP", "type": "special"},
    },
    "Adventurer": {
        "basic_attack": {"name": "Basic Attack", "tier": 1, "level_req": 1, "mp_cost": 0, "damage_bonus": 1, "description": "A simple but effective strike", "type": "active"},
        "explore": {"name": "Explore", "tier": 1, "level_req": 1, "mp_cost": 1, "description": "Search the area thoroughly", "type": "utility"},
        "first_aid": {"name": "First Aid", "tier": 2, "level_req": 3, "mp_cost": 3, "description": "Basic healing", "type": "heal", "heal_amount": 10},
        "adaptable": {"name": "Adaptable", "tier": 2, "level_req": 5, "mp_cost": 0, "description": "Passive: +1 to all stats", "type": "passive"},
        "survivor": {"name": "Survivor", "tier": 3, "level_req": 7, "mp_cost": 0, "description": "Passive: auto-heal 5 HP per round when below 25%", "type": "passive"},
    },
}


async def get_unlocked_skills(character_id: int) -> list:
    """Get all skills unlocked by a character."""
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT * FROM character_skills WHERE character_id = ?", (character_id,)
        )
        return [dict(r) for r in await cursor.fetchall()]


async def unlock_skill(character_id: int, skill_key: str, char_class: str) -> dict:
    """Unlock a skill from the class skill tree."""
    tree = SKILL_TREES.get(char_class)
    if not tree or skill_key not in tree:
        raise ValueError(f"Unknown skill: {skill_key}")

    skill = tree[skill_key]

    # Check if already unlocked
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT id FROM character_skills WHERE character_id = ? AND skill_key = ?",
            (character_id, skill_key),
        )
        if await cursor.fetchone():
            raise ValueError("Skill already unlocked")

        # Check level requirement
        cursor = await db.execute("SELECT level FROM characters WHERE id = ?", (character_id,))
        row = await cursor.fetchone()
        if not row or row["level"] < skill["level_req"]:
            raise ValueError(f"Requires level {skill['level_req']}")

        # Check tier prerequisites — must have at least one skill from previous tier
        if skill["tier"] > 1:
            prev_tier = skill["tier"] - 1
            prev_skills = [k for k, v in tree.items() if v["tier"] == prev_tier]
            cursor = await db.execute(
                f"SELECT COUNT(*) FROM character_skills WHERE character_id = ? AND skill_key IN ({','.join('?' * len(prev_skills))})",
                (character_id, *prev_skills),
            )
            count = (await cursor.fetchone())[0]
            if count == 0:
                raise ValueError(f"Must unlock a tier {prev_tier} skill first")

        await db.execute(
            "INSERT INTO character_skills (character_id, skill_key, skill_name, tier) VALUES (?,?,?,?)",
            (character_id, skill_key, skill["name"], skill["tier"]),
        )
        await db.commit()

    return {"unlocked": skill_key, "skill": skill}


def get_skill_tree(char_class: str) -> dict:
    """Get the full skill tree for a class."""
    return SKILL_TREES.get(char_class, SKILL_TREES["Adventurer"])
