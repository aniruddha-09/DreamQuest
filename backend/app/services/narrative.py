import json
import re
from typing import AsyncGenerator, Optional
from backend.app.core.database import get_db
from backend.app.core.config import settings
from backend.app.services.providers import get_provider
from backend.app.utils.logger import logger


GENRE_THEMES = {
    "fantasy": "medieval fantasy with magic, dragons, ancient kingdoms, enchanted forests, and mythical creatures",
    "sci-fi": "futuristic science fiction with space travel, alien civilizations, advanced technology, and cybernetic enhancements",
    "horror": "dark horror with eldritch abominations, cursed locations, supernatural phenomena, and psychological dread",
    "steampunk": "Victorian-era steampunk with clockwork machinery, airships, steam-powered inventions, and industrial intrigue",
    "post-apocalyptic": "post-apocalyptic wasteland with mutants, resource scarcity, ruined cities, warring factions, and survival",
    "mythological": "ancient mythological world with gods, titans, legendary heroes, divine quests, and sacred artifacts",
    "pirate": "age of piracy with treasure hunts, naval battles, cursed seas, ghost ships, and hidden islands",
    "western": "wild west frontier with outlaws, gold rushes, frontier justice, saloon showdowns, and harsh deserts",
}

DIFFICULTY_MODIFIERS = {
    "easy": "Be generous with rewards, enemies are weaker, provide helpful hints. Player rarely faces mortal danger.",
    "normal": "Balanced challenge with fair encounters, reasonable rewards, and meaningful choices. Some risk of character death.",
    "hard": "Tough enemies, scarce resources, harsh consequences for failures. Character death is a real threat.",
    "nightmare": "Brutal difficulty. Enemies are overpowered, resources nearly nonexistent, traps everywhere. Death lurks around every corner. No mercy.",
}


def build_system_prompt(genre: str, difficulty: str, world_setting: str, character: dict) -> str:
    """Build the dungeon master system prompt."""
    theme = GENRE_THEMES.get(genre, GENRE_THEMES["fantasy"])
    diff_mod = DIFFICULTY_MODIFIERS.get(difficulty, DIFFICULTY_MODIFIERS["normal"])

    skills = "Basic Attack, Explore"
    from backend.app.utils.dice import CLASSES
    class_data = CLASSES.get(character.get("char_class", "Adventurer"), {})
    if class_data.get("skills"):
        skills = ", ".join(class_data["skills"])

    return f"""You are the Dungeon Master for an interactive RPG adventure set in a {theme} world.
{f'World setting: {world_setting}' if world_setting else ''}

PLAYER CHARACTER:
- Name: {character['name']}
- Race: {character['race']} | Class: {character['char_class']}
- Level: {character['level']} | HP: {character['hp']}/{character['max_hp']} | MP: {character['mp']}/{character['max_mp']}
- STR: {character['strength']} | DEX: {character['dexterity']} | INT: {character['intelligence']}
- WIS: {character['wisdom']} | CON: {character['constitution']} | CHA: {character['charisma']}
- Gold: {character['gold']}
- Skills: {skills}
- Backstory: {character.get('backstory', 'Unknown')}
- Personality: {character.get('personality', 'Adventurous')}

DIFFICULTY: {difficulty.upper()}
{diff_mod}

RULES:
1. Narrate in second person ("You step into the dark cavern...")
2. Be vivid, atmospheric, and immersive. Use sensory details.
3. After each narrative segment, provide 3-4 choices for the player. Format choices as a JSON array.
4. When combat occurs, describe it dramatically but let the game engine handle dice rolls and damage.
5. Track the narrative coherently — remember what happened before.
6. Include skill checks when appropriate (persuasion, stealth, perception, etc.)
7. Award XP and gold for accomplishments. Suggest specific amounts.
8. Create interesting NPCs with names and personalities.
9. Generate loot and treasure appropriate to the situation.
10. Build tension and create memorable moments.

RESPONSE FORMAT:
Always end your response with a choices block in this exact format:
[CHOICES]
["Choice 1 description", "Choice 2 description", "Choice 3 description"]
[/CHOICES]

If suggesting XP/gold rewards, include:
[REWARDS]
{{"xp": <number>, "gold": <number>}}
[/REWARDS]

If suggesting items found, include:
[ITEMS]
[{{"name": "Item Name", "type": "weapon/armor/potion/scroll/accessory/food/key/misc", "description": "...", "rarity": "common/uncommon/rare/epic/legendary", "value": <gold_value>}}]
[/ITEMS]

If combat should start, include:
[COMBAT]
{{"enemy": "Enemy Name", "enemy_hp": <number>, "enemy_armor": <number>, "enemy_damage": "1d8+2"}}
[/COMBAT]"""


async def get_narrative_history(session_id: int, limit: int = None) -> list:
    """Get recent narrative entries for context."""
    max_entries = limit or settings.max_history_context
    async with get_db() as db:
        cursor = await db.execute(
            """SELECT entry_type, speaker, content FROM narrative_entries
               WHERE session_id = ? ORDER BY turn_number DESC LIMIT ?""",
            (session_id, max_entries),
        )
        rows = await cursor.fetchall()
        return [{"role": "assistant" if r["speaker"] == "dm" else "user", "content": r["content"]} for r in reversed(rows)]


async def save_narrative_entry(session_id: int, turn_number: int, entry_type: str,
                                speaker: str, content: str, choices: list = None,
                                roll_result: str = "", metadata: dict = None):
    async with get_db() as db:
        await db.execute(
            """INSERT INTO narrative_entries (session_id, turn_number, entry_type, speaker, content,
               choices, roll_result, metadata) VALUES (?,?,?,?,?,?,?,?)""",
            (session_id, turn_number, entry_type, speaker, content,
             json.dumps(choices or []), roll_result, json.dumps(metadata or {})),
        )
        # Update turn count
        await db.execute(
            "UPDATE game_sessions SET turn_count = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (turn_number, session_id),
        )
        await db.commit()


def parse_narrative_response(content: str) -> dict:
    """Parse DM response for choices, rewards, items, and combat triggers."""
    result = {"narrative": content, "choices": [], "rewards": None, "items": [], "combat": None}

    # Extract choices
    choices_match = re.search(r'\[CHOICES\]\s*(\[.*?\])\s*\[/CHOICES\]', content, re.DOTALL)
    if choices_match:
        try:
            result["choices"] = json.loads(choices_match.group(1))
        except json.JSONDecodeError:
            pass
        result["narrative"] = content[:choices_match.start()].strip()

    # Extract rewards
    rewards_match = re.search(r'\[REWARDS\]\s*(\{.*?\})\s*\[/REWARDS\]', content, re.DOTALL)
    if rewards_match:
        try:
            result["rewards"] = json.loads(rewards_match.group(1))
        except json.JSONDecodeError:
            pass
        result["narrative"] = result["narrative"].replace(rewards_match.group(0), "").strip()

    # Extract items
    items_match = re.search(r'\[ITEMS\]\s*(\[.*?\])\s*\[/ITEMS\]', content, re.DOTALL)
    if items_match:
        try:
            result["items"] = json.loads(items_match.group(1))
        except json.JSONDecodeError:
            pass
        result["narrative"] = result["narrative"].replace(items_match.group(0), "").strip()

    # Extract combat
    combat_match = re.search(r'\[COMBAT\]\s*(\{.*?\})\s*\[/COMBAT\]', content, re.DOTALL)
    if combat_match:
        try:
            result["combat"] = json.loads(combat_match.group(1))
        except json.JSONDecodeError:
            pass
        result["narrative"] = result["narrative"].replace(combat_match.group(0), "").strip()

    return result


async def generate_narrative(session: dict, character: dict, player_action: str,
                              action_context: str = "", provider_name: str = None) -> dict:
    """Generate AI narrative response for a player action."""
    system_prompt = build_system_prompt(
        session["genre"], session["difficulty"], session["world_setting"], character
    )

    history = await get_narrative_history(session["id"])

    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(history)

    user_content = player_action
    if action_context:
        user_content += f"\n\n[GAME CONTEXT: {action_context}]"
    messages.append({"role": "user", "content": user_content})

    provider = get_provider(provider_name)
    raw_response = await provider.generate(
        messages, max_tokens=settings.max_narrative_tokens, temperature=0.9
    )

    parsed = parse_narrative_response(raw_response)

    # Save entries
    turn = session["turn_count"] + 1
    await save_narrative_entry(session["id"], turn, "action", "player", player_action)
    await save_narrative_entry(
        session["id"], turn, "narrative", "dm", parsed["narrative"],
        choices=parsed["choices"], metadata={"raw_response_length": len(raw_response)}
    )

    return {
        "turn": turn,
        "narrative": parsed["narrative"],
        "choices": parsed["choices"],
        "rewards": parsed["rewards"],
        "items": parsed["items"],
        "combat": parsed["combat"],
    }


async def generate_narrative_stream(session: dict, character: dict, player_action: str,
                                     action_context: str = "", provider_name: str = None) -> AsyncGenerator[str, None]:
    """Stream narrative response token by token."""
    system_prompt = build_system_prompt(
        session["genre"], session["difficulty"], session["world_setting"], character
    )

    history = await get_narrative_history(session["id"])
    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(history)

    user_content = player_action
    if action_context:
        user_content += f"\n\n[GAME CONTEXT: {action_context}]"
    messages.append({"role": "user", "content": user_content})

    provider = get_provider(provider_name)
    full_response = ""

    async for chunk in provider.stream(messages, max_tokens=settings.max_narrative_tokens, temperature=0.9):
        full_response += chunk
        yield chunk

    # Save after stream completes
    parsed = parse_narrative_response(full_response)
    turn = session["turn_count"] + 1
    await save_narrative_entry(session["id"], turn, "action", "player", player_action)
    await save_narrative_entry(
        session["id"], turn, "narrative", "dm", parsed["narrative"],
        choices=parsed["choices"], metadata={"streamed": True}
    )

    # Yield parsed metadata as final event
    yield f"\n[PARSED]{json.dumps({'choices': parsed['choices'], 'rewards': parsed['rewards'], 'items': parsed['items'], 'combat': parsed['combat']})}"


async def generate_opening_narrative(session: dict, character: dict, provider_name: str = None) -> dict:
    """Generate the opening scene for a new adventure."""
    return await generate_narrative(
        session, character,
        f"I am {character['name']}, a {character['race']} {character['char_class']}. I begin my adventure. Set the scene and introduce the world.",
        provider_name=provider_name,
    )
