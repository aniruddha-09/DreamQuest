"""Lore codex — collectible world-building entries unlocked through gameplay."""
import json
from backend.app.core.database import get_db
from backend.app.utils.logger import logger


LORE_ENTRIES = {
    # Races
    "human_lore": {"category": "races", "title": "Humans", "content": "Adaptable and ambitious, humans are the most widespread race. Their short lifespans drive them to achieve greatness in remarkably brief periods. Masters of diplomacy and trade, they built the great cities of the realm.", "unlock_hint": "Create a Human character"},
    "elf_lore": {"category": "races", "title": "Elves", "content": "The eldest of the mortal races, elves live for millennia. Their deep connection to magic and nature gives them preternatural grace and wisdom. They guard the ancient forests and maintain the ley lines that channel magical energy across the world.", "unlock_hint": "Create an Elf character"},
    "dwarf_lore": {"category": "races", "title": "Dwarves", "content": "Born of stone and fire, dwarves carved their kingdoms deep beneath the mountains. Master craftsmen and fierce warriors, they value honor, kinship, and the ring of hammer on anvil above all else.", "unlock_hint": "Create a Dwarf character"},
    "orc_lore": {"category": "races", "title": "Orcs", "content": "Once feared as mindless brutes, orcs have evolved into a proud warrior culture. Their shamans command elemental forces, and their battle tactics are studied in military academies across the realm.", "unlock_hint": "Create an Orc character"},
    # World
    "eldoria": {"category": "world", "title": "The Realm of Eldoria", "content": "Eldoria spans three continents surrounded by the Endless Sea. Ancient ley lines crisscross the land, converging at places of great power. The realm has seen the rise and fall of twelve great empires, each leaving behind ruins that adventurers still explore.", "unlock_hint": "Begin your first adventure"},
    "shadow_war": {"category": "history", "title": "The Shadow War", "content": "A thousand years ago, the Lich King Morvathis nearly conquered all of Eldoria. The united armies of every race barely held the line at the Battle of Ironpeak. Though defeated, Morvathis's phylactery was never found.", "unlock_hint": "Reach the Ancient Ruins"},
    "dragon_pact": {"category": "history", "title": "The Dragon Pact", "content": "Dragons once ruled the skies unchallenged until the First Dragonslayer forged the Fang Blade from a fallen dragon's tooth. The surviving dragons retreated to their peaks and struck a pact: they would not burn the cities if mortals would not hunt their young.", "unlock_hint": "Encounter a dragon"},
    # Magic
    "arcane_arts": {"category": "magic", "title": "The Arcane Arts", "content": "Magic flows through ley lines — invisible channels of energy woven into the world's fabric. Mages tap these lines to cast spells, though drawing too much can cause a Surge — an uncontrolled release of magical energy with unpredictable effects.", "unlock_hint": "Cast your first spell"},
    "necromancy": {"category": "magic", "title": "Necromancy", "content": "The forbidden school of magic that deals with death and undeath. While healing magic is its benign cousin, true necromancy binds departed souls to serve the caster. The practice was outlawed after the Shadow War.", "unlock_hint": "Encounter undead enemies"},
    # Factions
    "adventurers_guild": {"category": "factions", "title": "The Adventurers' Guild", "content": "Founded 300 years ago, the Guild registers, trains, and assigns quests to adventurers. Members pay 10% of their earnings in exchange for access to guild halls, bounty boards, and a network of support across every major settlement.", "unlock_hint": "Complete your first quest"},
    "iron_order": {"category": "factions", "title": "The Iron Order", "content": "An elite military order sworn to protect the realm from supernatural threats. Their members undergo rigorous training in both martial and magical combat. They maintain the Wardstones that keep ancient evils sealed.", "unlock_hint": "Reach level 5"},
}


async def unlock_lore(session_id: int, user_id: int, lore_key: str) -> dict | None:
    """Unlock a lore entry for the user."""
    if lore_key not in LORE_ENTRIES:
        return None

    entry = LORE_ENTRIES[lore_key]

    async with get_db() as db:
        # Check if already unlocked
        cursor = await db.execute(
            "SELECT id FROM lore_codex WHERE user_id = ? AND lore_key = ?",
            (user_id, lore_key),
        )
        if await cursor.fetchone():
            return None  # Already unlocked

        await db.execute(
            """INSERT INTO lore_codex (user_id, session_id, lore_key, category, title, content)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (user_id, session_id, lore_key, entry["category"], entry["title"], entry["content"]),
        )
        await db.commit()

    return {"lore_key": lore_key, "category": entry["category"],
            "title": entry["title"], "content": entry["content"], "new": True}


async def get_unlocked_lore(user_id: int, category: str = None) -> list:
    """Get all unlocked lore entries for a user, optionally filtered by category."""
    async with get_db() as db:
        if category:
            cursor = await db.execute(
                "SELECT * FROM lore_codex WHERE user_id = ? AND category = ? ORDER BY unlocked_at",
                (user_id, category),
            )
        else:
            cursor = await db.execute(
                "SELECT * FROM lore_codex WHERE user_id = ? ORDER BY category, unlocked_at",
                (user_id,),
            )
        rows = await cursor.fetchall()
    return [dict(r) for r in rows]


async def get_lore_progress(user_id: int) -> dict:
    """Get lore collection progress."""
    unlocked = await get_unlocked_lore(user_id)
    unlocked_keys = {e["lore_key"] for e in unlocked}
    total = len(LORE_ENTRIES)

    categories = {}
    for key, entry in LORE_ENTRIES.items():
        cat = entry["category"]
        if cat not in categories:
            categories[cat] = {"total": 0, "unlocked": 0}
        categories[cat]["total"] += 1
        if key in unlocked_keys:
            categories[cat]["unlocked"] += 1

    return {
        "total": total,
        "unlocked": len(unlocked_keys),
        "percentage": round(len(unlocked_keys) / total * 100, 1) if total > 0 else 0,
        "categories": categories,
        "locked_hints": [
            {"key": k, "category": v["category"], "hint": v["unlock_hint"]}
            for k, v in LORE_ENTRIES.items() if k not in unlocked_keys
        ],
    }
