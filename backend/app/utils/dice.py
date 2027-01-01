import random
from typing import Tuple


def roll_dice(num: int = 1, sides: int = 20) -> Tuple[list, int]:
    """Roll dice and return individual rolls + total."""
    rolls = [random.randint(1, sides) for _ in range(num)]
    return rolls, sum(rolls)


def roll_d20() -> int:
    return random.randint(1, 20)


def roll_d6() -> int:
    return random.randint(1, 6)


def stat_roll() -> int:
    """Roll 4d6 drop lowest for character stat generation."""
    rolls = [random.randint(1, 6) for _ in range(4)]
    rolls.sort(reverse=True)
    return sum(rolls[:3])


def skill_check(stat_modifier: int, difficulty: int = 10) -> dict:
    """Perform a D20 skill check against difficulty class."""
    roll = roll_d20()
    total = roll + stat_modifier
    critical = roll == 20
    fumble = roll == 1

    if fumble:
        success = False
    elif critical:
        success = True
    else:
        success = total >= difficulty

    return {
        "roll": roll,
        "modifier": stat_modifier,
        "total": total,
        "difficulty": difficulty,
        "success": success,
        "critical": critical,
        "fumble": fumble,
    }


def combat_roll(attacker_str: int, defender_armor: int = 10) -> dict:
    """Roll to hit in combat."""
    modifier = (attacker_str - 10) // 2
    check = skill_check(modifier, defender_armor)
    damage = 0
    if check["success"]:
        _, damage = roll_dice(1, 8)
        damage += modifier
        if check["critical"]:
            _, bonus = roll_dice(1, 8)
            damage += bonus
        damage = max(1, damage)
    return {**check, "damage": damage}


def calculate_stat_modifier(stat: int) -> int:
    return (stat - 10) // 2


RACES = {
    "Human": {"str": 1, "dex": 1, "int": 1, "wis": 1, "con": 1, "cha": 1},
    "Elf": {"str": 0, "dex": 2, "int": 1, "wis": 1, "con": -1, "cha": 1},
    "Dwarf": {"str": 2, "dex": 0, "int": 0, "wis": 1, "con": 2, "cha": -1},
    "Halfling": {"str": -1, "dex": 2, "int": 0, "wis": 1, "con": 1, "cha": 2},
    "Orc": {"str": 3, "dex": 0, "int": -1, "wis": 0, "con": 2, "cha": -1},
    "Dragonborn": {"str": 2, "dex": 0, "int": 0, "wis": 0, "con": 1, "cha": 2},
    "Tiefling": {"str": 0, "dex": 0, "int": 2, "wis": 0, "con": 0, "cha": 2},
    "Gnome": {"str": -1, "dex": 1, "int": 3, "wis": 1, "con": 0, "cha": 0},
}

CLASSES = {
    "Adventurer": {"hp": 10, "mp": 5, "primary": "str", "skills": ["Basic Attack", "Explore"]},
    "Warrior": {"hp": 14, "mp": 2, "primary": "str", "skills": ["Power Strike", "Shield Bash", "Battle Cry"]},
    "Mage": {"hp": 6, "mp": 15, "primary": "int", "skills": ["Fireball", "Ice Shield", "Arcane Missile"]},
    "Rogue": {"hp": 8, "mp": 6, "primary": "dex", "skills": ["Backstab", "Stealth", "Lockpick"]},
    "Cleric": {"hp": 10, "mp": 12, "primary": "wis", "skills": ["Heal", "Smite", "Bless"]},
    "Ranger": {"hp": 10, "mp": 6, "primary": "dex", "skills": ["Arrow Volley", "Track", "Animal Bond"]},
    "Bard": {"hp": 8, "mp": 10, "primary": "cha", "skills": ["Inspire", "Charm", "Lullaby"]},
    "Necromancer": {"hp": 6, "mp": 14, "primary": "int", "skills": ["Raise Dead", "Life Drain", "Shadow Bolt"]},
}

GENRES = ["fantasy", "sci-fi", "horror", "steampunk", "post-apocalyptic", "mythological", "pirate", "western"]
DIFFICULTIES = ["easy", "normal", "hard", "nightmare"]
