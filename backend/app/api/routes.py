import json
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from typing import Optional

from backend.app.core.auth import require_user, get_current_user, register_user, authenticate_user
from backend.app.core.cache import cache_get, cache_set, cache_delete
from backend.app.models.schemas import (
    RegisterRequest, LoginRequest, AuthResponse,
    CharacterCreate, CharacterUpdate, CharacterResponse,
    SessionCreate, SessionResponse,
    PlayerAction, CombatAction,
    ItemResponse, LeaderboardEntry, AchievementResponse,
    SkillUnlockRequest, CraftRequest, TravelRequest,
    GuildCreate, GuildContribute, TradeOfferCreate, CharacterImportRequest,
)
from backend.app.services.game_engine import (
    create_character, get_character, list_characters, delete_character,
    create_session, get_session, list_sessions, end_session,
    add_item, get_inventory, use_item,
    get_achievements, get_leaderboard,
    gain_experience, add_gold, heal_character,
)
from backend.app.services.narrative import (
    generate_narrative, generate_narrative_stream, generate_opening_narrative,
    get_narrative_history,
)
from backend.app.services.combat import get_combat, start_combat, end_combat
from backend.app.services.world import (
    get_world_state, set_world_state, update_location, update_quest,
    complete_quest, get_session_summary, get_npcs,
)
from backend.app.services.skills import get_skill_tree, unlock_skill, get_unlocked_skills
from backend.app.services.crafting import get_all_recipes, craft_item
from backend.app.services.status_effects import STATUS_EFFECTS, ENVIRONMENTAL_HAZARDS
from backend.app.services.boss import (
    BOSS_TEMPLATES, start_boss_fight, get_active_boss, end_boss_fight, get_boss_for_genre,
)
from backend.app.services.party import create_party, join_party, leave_party, get_party, get_party_for_session, disband_party
from backend.app.services.map import get_world_map, get_explored_regions, explore_region, travel_to, get_map_data
from backend.app.services.quests import generate_side_quest, get_active_quests, update_quest_progress, complete_quest as complete_side_quest, abandon_quest
from backend.app.services.lore import unlock_lore, get_unlocked_lore, get_lore_progress
from backend.app.services.weather import get_weather, advance_time, get_combined_effects
from backend.app.services.guild import (
    create_guild, join_guild, leave_guild, get_guild, get_user_guild,
    contribute_gold, list_guilds, disband_guild,
)
from backend.app.services.trading import create_trade_offer, accept_trade, decline_trade, cancel_trade, get_pending_trades
from backend.app.services.analytics import (
    log_event, get_session_analytics, get_user_analytics,
    calculate_difficulty_scale, export_character, import_character,
)
from backend.app.utils.dice import RACES, CLASSES, GENRES, DIFFICULTIES, skill_check, calculate_stat_modifier
from backend.app.utils.logger import logger

router = APIRouter()


# ── Auth ──

@router.post("/auth/register", response_model=AuthResponse)
async def api_register(req: RegisterRequest):
    try:
        result = await register_user(req.username, req.email, req.password)
        return result
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/auth/login", response_model=AuthResponse)
async def api_login(req: LoginRequest):
    result = await authenticate_user(req.username, req.password)
    if not result:
        raise HTTPException(401, "Invalid credentials")
    return result


@router.get("/auth/me")
async def api_me(user=Depends(require_user)):
    return {"id": user["id"], "username": user["username"], "email": user["email"]}


# ── Game Config ──

@router.get("/game/config")
async def game_config():
    return {
        "races": {name: {"bonuses": bonuses} for name, bonuses in RACES.items()},
        "classes": {name: {"hp": d["hp"], "mp": d["mp"], "primary": d["primary"], "skills": d["skills"]} for name, d in CLASSES.items()},
        "genres": GENRES,
        "difficulties": DIFFICULTIES,
    }


# ── Characters ──

@router.post("/characters")
async def api_create_character(req: CharacterCreate, user=Depends(require_user)):
    try:
        char = await create_character(user["id"], req.name, req.race, req.char_class, req.backstory, req.personality)
        return char
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/characters")
async def api_list_characters(user=Depends(require_user)):
    return await list_characters(user["id"])


@router.get("/characters/{char_id}")
async def api_get_character(char_id: int, user=Depends(require_user)):
    char = await get_character(char_id, user["id"])
    if not char:
        raise HTTPException(404, "Character not found")
    return char


@router.delete("/characters/{char_id}")
async def api_delete_character(char_id: int, user=Depends(require_user)):
    if not await delete_character(char_id, user["id"]):
        raise HTTPException(404, "Character not found")
    return {"deleted": True}


# ── Sessions ──

@router.post("/sessions")
async def api_create_session(req: SessionCreate, user=Depends(require_user)):
    try:
        session = await create_session(
            user["id"], req.character_id, req.genre, req.difficulty, req.world_setting, req.title
        )
        # Generate opening narrative
        char = await get_character(req.character_id, user["id"])
        opening = await generate_opening_narrative(session, char)
        return {"session": session, "opening": opening}
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/sessions")
async def api_list_sessions(user=Depends(require_user), status: Optional[str] = None):
    return await list_sessions(user["id"], status)


@router.get("/sessions/{session_id}")
async def api_get_session(session_id: int, user=Depends(require_user)):
    session = await get_session(session_id, user["id"])
    if not session:
        raise HTTPException(404, "Session not found")

    char = await get_character(session["character_id"], user["id"])
    inventory = await get_inventory(session_id, session["character_id"])
    summary = await get_session_summary(session_id)
    combat = get_combat(session_id)

    return {
        "session": session,
        "character": char,
        "inventory": inventory,
        "summary": summary,
        "in_combat": combat is not None and combat.active,
        "combat_state": {
            "enemy": combat.enemy,
            "round": combat.round,
            "log": combat.log[-5:],
        } if combat and combat.active else None,
    }


@router.post("/sessions/{session_id}/end")
async def api_end_session(session_id: int, user=Depends(require_user)):
    if not await end_session(session_id, user["id"]):
        raise HTTPException(404, "Active session not found")
    return {"ended": True}


# ── Game Actions ──

@router.post("/sessions/{session_id}/action")
async def api_player_action(session_id: int, req: PlayerAction, user=Depends(require_user)):
    session = await get_session(session_id, user["id"])
    if not session:
        raise HTTPException(404, "Session not found")
    if session["status"] != "active":
        raise HTTPException(400, "Session is not active")

    char = await get_character(session["character_id"], user["id"])
    if not char["alive"]:
        raise HTTPException(400, "Character is dead")

    # Check if in combat
    combat = get_combat(session_id)
    if combat and combat.active:
        raise HTTPException(400, "In combat — use /combat endpoint")

    # Build action context
    context_parts = []
    if req.action_type == "skill_check":
        stat_name = req.target or "wisdom"
        stat_map = {"str": "strength", "dex": "dexterity", "int": "intelligence",
                    "wis": "wisdom", "con": "constitution", "cha": "charisma",
                    "strength": "strength", "dexterity": "dexterity", "intelligence": "intelligence",
                    "wisdom": "wisdom", "constitution": "constitution", "charisma": "charisma"}
        stat_key = stat_map.get(stat_name.lower(), "wisdom")
        mod = calculate_stat_modifier(char.get(stat_key, 10))
        check = skill_check(mod)
        context_parts.append(
            f"Skill check ({stat_key}): rolled {check['roll']} + {check['modifier']} = {check['total']} "
            f"vs DC {check['difficulty']} → {'SUCCESS' if check['success'] else 'FAILURE'}"
            f"{' (CRITICAL!)' if check['critical'] else ''}{' (FUMBLE!)' if check['fumble'] else ''}"
        )

    context = "; ".join(context_parts) if context_parts else ""

    result = await generate_narrative(session, char, req.action, context)

    # Process rewards
    if result.get("rewards"):
        rewards = result["rewards"]
        if rewards.get("xp"):
            xp_result = await gain_experience(char["id"], rewards["xp"])
            result["xp_result"] = xp_result
        if rewards.get("gold"):
            await add_gold(char["id"], rewards["gold"])

    # Process items
    if result.get("items"):
        added_items = []
        for item_data in result["items"]:
            try:
                item = await add_item(
                    session_id, char["id"],
                    item_data["name"], item_data.get("type", "misc"),
                    item_data.get("description", ""), 1,
                    item_data.get("rarity", "common"), item_data.get("value", 0),
                )
                added_items.append(item)
            except ValueError:
                pass
        result["items_added"] = added_items

    # Process combat trigger
    if result.get("combat"):
        enemy_data = result["combat"]
        enemy = {
            "name": enemy_data["enemy"],
            "hp": enemy_data.get("enemy_hp", 20),
            "armor": enemy_data.get("enemy_armor", 10),
            "damage": enemy_data.get("enemy_damage", "1d6+2"),
        }
        combat_state = start_combat(session_id, char, enemy)
        result["combat_started"] = True
        result["combat_enemy"] = enemy

    # Update location if DM mentions a new area
    char = await get_character(session["character_id"], user["id"])
    result["character"] = char

    return result


@router.post("/sessions/{session_id}/action/stream")
async def api_player_action_stream(session_id: int, req: PlayerAction, user=Depends(require_user)):
    session = await get_session(session_id, user["id"])
    if not session:
        raise HTTPException(404, "Session not found")
    if session["status"] != "active":
        raise HTTPException(400, "Session is not active")

    char = await get_character(session["character_id"], user["id"])
    if not char["alive"]:
        raise HTTPException(400, "Character is dead")

    async def event_stream():
        async for chunk in generate_narrative_stream(session, char, req.action):
            if chunk.startswith("\n[PARSED]"):
                yield f"data: {json.dumps({'type': 'parsed', 'data': json.loads(chunk[9:])})}\n\n"
            else:
                yield f"data: {json.dumps({'type': 'token', 'content': chunk})}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


# ── Combat ──

@router.post("/sessions/{session_id}/combat")
async def api_combat_action(session_id: int, req: CombatAction, user=Depends(require_user)):
    session = await get_session(session_id, user["id"])
    if not session:
        raise HTTPException(404, "Session not found")

    combat = get_combat(session_id)
    if not combat or not combat.active:
        raise HTTPException(400, "Not in combat")

    char = await get_character(session["character_id"], user["id"])
    results = {"player_action": None, "enemy_action": None, "combat_over": False, "outcome": None}

    if req.action == "attack":
        results["player_action"] = await combat.player_attack()
    elif req.action == "defend":
        results["player_action"] = await combat.player_defend()
    elif req.action == "spell":
        results["player_action"] = await combat.player_spell(req.spell_name or "Magic Missile")
    elif req.action == "flee":
        flee_result = await combat.attempt_flee()
        results["player_action"] = flee_result
        if flee_result["success"]:
            end_combat(session_id)
            results["combat_over"] = True
            results["outcome"] = "fled"
            return results
    elif req.action == "use_item":
        if req.item_id:
            item_result = await use_item(req.item_id, char["id"])
            results["player_action"] = {"action": "use_item", "result": item_result}
        else:
            raise HTTPException(400, "item_id required for use_item")
    else:
        raise HTTPException(400, f"Unknown combat action: {req.action}")

    # Check if enemy is dead
    if combat.enemy["hp"] <= 0:
        victory = await combat.resolve_victory(user["id"])
        end_combat(session_id)
        results["combat_over"] = True
        results["outcome"] = victory

        # Generate victory narrative
        char = await get_character(session["character_id"], user["id"])
        narrative = await generate_narrative(
            session, char,
            f"I defeated {combat.enemy['name']} in combat!",
            f"Player won combat in {combat.round} rounds. Gained {victory['xp_gained']} XP and {victory['gold_gained']} gold."
            + (f" LEVELED UP to {victory['new_level']}!" if victory['leveled_up'] else ""),
        )
        results["narrative"] = narrative
        return results

    # Enemy turn (unless player defended — reduced damage)
    if req.action != "flee":
        enemy_result = await combat.enemy_attack()
        if req.action == "defend":
            # Halve damage on defend
            if enemy_result["success"] and enemy_result["damage"] > 0:
                reduced = enemy_result["damage"] // 2
                restored = enemy_result["damage"] - reduced
                if restored > 0:
                    await heal_character(char["id"], restored)
                    combat.character["hp"] += restored
                    enemy_result["description"] += f" ({char['name']}'s defense absorbs {restored} damage!)"
                    enemy_result["damage"] = reduced

        results["enemy_action"] = enemy_result

    # Check if player is dead
    if combat.character["hp"] <= 0:
        defeat = await combat.resolve_defeat(user["id"], user["username"])
        end_combat(session_id)
        results["combat_over"] = True
        results["outcome"] = defeat
        return results

    results["combat_state"] = {
        "player_hp": combat.character["hp"],
        "enemy_hp": combat.enemy["hp"],
        "enemy_name": combat.enemy["name"],
        "round": combat.round,
    }

    return results


# ── Inventory ──

@router.get("/sessions/{session_id}/inventory")
async def api_get_inventory(session_id: int, user=Depends(require_user)):
    session = await get_session(session_id, user["id"])
    if not session:
        raise HTTPException(404, "Session not found")
    return await get_inventory(session_id, session["character_id"])


@router.post("/sessions/{session_id}/inventory/{item_id}/use")
async def api_use_item(session_id: int, item_id: int, user=Depends(require_user)):
    session = await get_session(session_id, user["id"])
    if not session:
        raise HTTPException(404, "Session not found")
    try:
        return await use_item(item_id, session["character_id"])
    except ValueError as e:
        raise HTTPException(404, str(e))


# ── World State ──

@router.get("/sessions/{session_id}/world")
async def api_world_state(session_id: int, user=Depends(require_user), category: Optional[str] = None):
    session = await get_session(session_id, user["id"])
    if not session:
        raise HTTPException(404, "Session not found")
    return await get_world_state(session_id, category)


@router.get("/sessions/{session_id}/npcs")
async def api_get_npcs(session_id: int, user=Depends(require_user)):
    session = await get_session(session_id, user["id"])
    if not session:
        raise HTTPException(404, "Session not found")
    return await get_npcs(session_id)


@router.get("/sessions/{session_id}/summary")
async def api_session_summary(session_id: int, user=Depends(require_user)):
    session = await get_session(session_id, user["id"])
    if not session:
        raise HTTPException(404, "Session not found")
    return await get_session_summary(session_id)


# ── Narrative History ──

@router.get("/sessions/{session_id}/history")
async def api_narrative_history(session_id: int, user=Depends(require_user), limit: int = Query(50, le=200)):
    session = await get_session(session_id, user["id"])
    if not session:
        raise HTTPException(404, "Session not found")

    from backend.app.core.database import get_db
    async with get_db() as db:
        cursor = await db.execute(
            """SELECT * FROM narrative_entries WHERE session_id = ?
               ORDER BY turn_number DESC, id DESC LIMIT ?""",
            (session_id, limit),
        )
        entries = [dict(r) for r in await cursor.fetchall()]
        for e in entries:
            e["choices"] = json.loads(e["choices"]) if isinstance(e["choices"], str) else e["choices"]
            e["metadata"] = json.loads(e["metadata"]) if isinstance(e["metadata"], str) else e["metadata"]
        return list(reversed(entries))


# ── Achievements & Leaderboard ──

@router.get("/achievements")
async def api_achievements(user=Depends(require_user), character_id: Optional[int] = None):
    return await get_achievements(user["id"], character_id)


@router.get("/leaderboard")
async def api_leaderboard(limit: int = Query(20, le=100)):
    cached = await cache_get("leaderboard")
    if cached:
        return json.loads(cached)
    data = await get_leaderboard(limit)
    await cache_set("leaderboard", json.dumps(data), ttl=60)
    return data


# ── Skill Trees ──

@router.get("/characters/{char_id}/skills")
async def api_get_skills(char_id: int, user=Depends(require_user)):
    char = await get_character(char_id, user["id"])
    if not char:
        raise HTTPException(404, "Character not found")
    tree = get_skill_tree(char["char_class"])
    unlocked = await get_unlocked_skills(char_id)
    unlocked_keys = {s["skill_key"] for s in unlocked}
    for skill in tree:
        skill["unlocked"] = skill["key"] in unlocked_keys
    return {"class": char["char_class"], "skills": tree, "unlocked": unlocked}


@router.post("/characters/{char_id}/skills/unlock")
async def api_unlock_skill(char_id: int, req: SkillUnlockRequest, user=Depends(require_user)):
    char = await get_character(char_id, user["id"])
    if not char:
        raise HTTPException(404, "Character not found")
    try:
        result = await unlock_skill(char_id, char["char_class"], char["level"], req.skill_key)
        return result
    except ValueError as e:
        raise HTTPException(400, str(e))


# ── Crafting ──

@router.get("/crafting/recipes")
async def api_get_recipes():
    return get_all_recipes()


@router.post("/sessions/{session_id}/craft")
async def api_craft_item(session_id: int, req: CraftRequest, user=Depends(require_user)):
    session = await get_session(session_id, user["id"])
    if not session:
        raise HTTPException(404, "Session not found")
    try:
        result = await craft_item(session_id, session["character_id"], req.recipe_key)
        return result
    except ValueError as e:
        raise HTTPException(400, str(e))


# ── World Map ──

@router.get("/sessions/{session_id}/map")
async def api_get_map(session_id: int, user=Depends(require_user)):
    session = await get_session(session_id, user["id"])
    if not session:
        raise HTTPException(404, "Session not found")
    explored = await get_explored_regions(session_id)
    return get_map_data(session["genre"], explored)


@router.post("/sessions/{session_id}/travel")
async def api_travel(session_id: int, req: TravelRequest, user=Depends(require_user)):
    session = await get_session(session_id, user["id"])
    if not session:
        raise HTTPException(404, "Session not found")
    try:
        result = await travel_to(session_id, session["current_location"], req.target_region, session["genre"])
        await update_location(session_id, req.target_region)

        # Advance time on travel
        time_result = await advance_time(session_id, hours=2)
        result["time"] = time_result

        # Random encounter → start combat
        if result.get("encounter"):
            enc = result["encounter"]
            char = await get_character(session["character_id"], user["id"])
            enemy = {"name": enc["enemy_name"], "hp": enc["enemy_hp"],
                     "armor": 10, "damage": f"1d6+{enc['enemy_attack']}"}
            start_combat(session_id, char, enemy)
            result["combat_started"] = True

        # Boss encounter
        if result.get("boss"):
            char = await get_character(session["character_id"], user["id"])
            boss = start_boss_fight(session_id, result["boss"], char["level"], session["difficulty"])
            result["boss_encounter"] = boss.get_state()

        return result
    except ValueError as e:
        raise HTTPException(400, str(e))


# ── Side Quests ──

@router.get("/sessions/{session_id}/quests")
async def api_get_quests(session_id: int, user=Depends(require_user)):
    session = await get_session(session_id, user["id"])
    if not session:
        raise HTTPException(404, "Session not found")
    return await get_active_quests(session_id)


@router.post("/sessions/{session_id}/quests/generate")
async def api_generate_quest(session_id: int, user=Depends(require_user)):
    session = await get_session(session_id, user["id"])
    if not session:
        raise HTTPException(404, "Session not found")
    char = await get_character(session["character_id"], user["id"])
    quest = await generate_side_quest(session_id, char["level"])
    return quest


@router.post("/quests/{quest_id}/progress")
async def api_quest_progress(quest_id: int, user=Depends(require_user)):
    try:
        return await update_quest_progress(quest_id)
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.post("/quests/{quest_id}/complete")
async def api_complete_quest(quest_id: int, user=Depends(require_user)):
    try:
        rewards = await complete_side_quest(quest_id)
        return rewards
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.post("/quests/{quest_id}/abandon")
async def api_abandon_quest(quest_id: int, user=Depends(require_user)):
    return await abandon_quest(quest_id)


# ── Weather ──

@router.get("/sessions/{session_id}/weather")
async def api_get_weather(session_id: int, user=Depends(require_user)):
    session = await get_session(session_id, user["id"])
    if not session:
        raise HTTPException(404, "Session not found")
    return await advance_time(session_id, hours=0)


@router.post("/sessions/{session_id}/rest")
async def api_rest(session_id: int, user=Depends(require_user)):
    """Rest for 8 hours — heals and advances time."""
    session = await get_session(session_id, user["id"])
    if not session:
        raise HTTPException(404, "Session not found")
    char = await get_character(session["character_id"], user["id"])
    heal_amount = max(5, char["max_hp"] // 4)
    await heal_character(char["id"], heal_amount)
    time_result = await advance_time(session_id, hours=8)
    return {"healed": heal_amount, "time": time_result}


# ── Lore Codex ──

@router.get("/lore")
async def api_get_lore(user=Depends(require_user), category: Optional[str] = None):
    return await get_unlocked_lore(user["id"], category)


@router.get("/lore/progress")
async def api_lore_progress(user=Depends(require_user)):
    return await get_lore_progress(user["id"])


# ── Guilds ──

@router.post("/guilds")
async def api_create_guild(req: GuildCreate, user=Depends(require_user)):
    try:
        return await create_guild(user["id"], req.name, req.description, req.emblem)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/guilds")
async def api_list_guilds():
    return await list_guilds()


@router.get("/guilds/me")
async def api_my_guild(user=Depends(require_user)):
    guild = await get_user_guild(user["id"])
    if not guild:
        return {"guild": None}
    return guild


@router.get("/guilds/{guild_id}")
async def api_get_guild(guild_id: int):
    guild = await get_guild(guild_id)
    if not guild:
        raise HTTPException(404, "Guild not found")
    return guild


@router.post("/guilds/{guild_id}/join")
async def api_join_guild(guild_id: int, user=Depends(require_user)):
    try:
        return await join_guild(guild_id, user["id"])
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/guilds/{guild_id}/leave")
async def api_leave_guild(guild_id: int, user=Depends(require_user)):
    try:
        return await leave_guild(guild_id, user["id"])
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/guilds/{guild_id}/contribute")
async def api_contribute_gold(guild_id: int, req: GuildContribute, user=Depends(require_user)):
    return await contribute_gold(guild_id, user["id"], req.gold)


@router.delete("/guilds/{guild_id}")
async def api_disband_guild(guild_id: int, user=Depends(require_user)):
    try:
        return await disband_guild(guild_id, user["id"])
    except ValueError as e:
        raise HTTPException(400, str(e))


# ── Trading ──

@router.post("/trading/offer")
async def api_create_trade(req: TradeOfferCreate, user=Depends(require_user)):
    chars = await list_characters(user["id"])
    if not chars:
        raise HTTPException(400, "No characters")
    return await create_trade_offer(
        user["id"], chars[0]["id"],
        req.to_user_id, req.to_character_id,
        req.offered_items, req.offered_gold,
        req.requested_items, req.requested_gold,
    )


@router.get("/trading/pending")
async def api_pending_trades(user=Depends(require_user)):
    return await get_pending_trades(user["id"])


@router.post("/trading/{trade_id}/accept")
async def api_accept_trade(trade_id: int, user=Depends(require_user)):
    try:
        return await accept_trade(trade_id, user["id"])
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/trading/{trade_id}/decline")
async def api_decline_trade(trade_id: int, user=Depends(require_user)):
    try:
        return await decline_trade(trade_id, user["id"])
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/trading/{trade_id}/cancel")
async def api_cancel_trade(trade_id: int, user=Depends(require_user)):
    try:
        return await cancel_trade(trade_id, user["id"])
    except ValueError as e:
        raise HTTPException(400, str(e))


# ── Analytics & Export ──

@router.get("/analytics/me")
async def api_user_analytics(user=Depends(require_user)):
    return await get_user_analytics(user["id"])


@router.get("/analytics/session/{session_id}")
async def api_session_analytics_endpoint(session_id: int, user=Depends(require_user)):
    session = await get_session(session_id, user["id"])
    if not session:
        raise HTTPException(404, "Session not found")
    return await get_session_analytics(session_id)


@router.get("/characters/{char_id}/export")
async def api_export_character(char_id: int, user=Depends(require_user)):
    try:
        return await export_character(char_id, user["id"])
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.post("/characters/import")
async def api_import_character(req: CharacterImportRequest, user=Depends(require_user)):
    try:
        return await import_character(user["id"], req.export_data)
    except ValueError as e:
        raise HTTPException(400, str(e))


# ── Boss Encounters ──

@router.get("/sessions/{session_id}/boss")
async def api_boss_state(session_id: int, user=Depends(require_user)):
    boss = get_active_boss(session_id)
    if not boss:
        return {"active": False}
    return {"active": True, **boss.get_state()}


@router.post("/sessions/{session_id}/boss/attack")
async def api_boss_attack(session_id: int, user=Depends(require_user)):
    session = await get_session(session_id, user["id"])
    if not session:
        raise HTTPException(404, "Session not found")

    boss = get_active_boss(session_id)
    if not boss:
        raise HTTPException(400, "No active boss fight")

    char = await get_character(session["character_id"], user["id"])
    from backend.app.utils.dice import combat_roll
    roll = combat_roll(char.get("strength", 10))
    damage_to_boss = max(1, roll["total_damage"])
    boss_hit = boss.take_damage(damage_to_boss)

    result = {
        "player_attack": {"roll": roll, "damage": damage_to_boss},
        "boss_hit": boss_hit,
        "boss_state": boss.get_state(),
    }

    if boss_hit["defeated"]:
        loot = boss.roll_loot()
        for drop in loot:
            await add_item(
                session_id, char["id"],
                drop["name"], drop["type"], f"Dropped by {boss.name}",
                drop.get("quantity", 1), drop["rarity"], drop["value"],
                drop.get("stats_bonus", {}),
            )
        xp_result = await gain_experience(char["id"], boss.xp_reward)
        await add_gold(char["id"], boss.gold_reward)
        end_boss_fight(session_id)
        result["victory"] = {
            "xp": boss.xp_reward, "gold": boss.gold_reward,
            "loot": loot, "xp_result": xp_result,
        }
        await log_event(session_id, user["id"], "boss_defeated", {"boss": boss.key})
        return result

    # Boss turn
    boss_turn = boss.boss_turn({"defense": char.get("constitution", 10)})
    total_damage = sum(e.get("damage", 0) for e in boss_turn["events"])
    if total_damage > 0:
        from backend.app.services.game_engine import apply_damage
        await apply_damage(char["id"], total_damage)

    result["boss_turn"] = boss_turn
    return result


# ── Party ──

@router.post("/sessions/{session_id}/party/create")
async def api_create_party(session_id: int, user=Depends(require_user)):
    session = await get_session(session_id, user["id"])
    if not session:
        raise HTTPException(404, "Session not found")
    return await create_party(user["id"], session["character_id"], session_id)


@router.get("/sessions/{session_id}/party")
async def api_get_party(session_id: int, user=Depends(require_user)):
    party = await get_party_for_session(session_id)
    if not party:
        return {"party": None}
    return party


# ── NPC Reputation ──

@router.get("/sessions/{session_id}/npc-reputation")
async def api_npc_reputation(session_id: int, user=Depends(require_user)):
    session = await get_session(session_id, user["id"])
    if not session:
        raise HTTPException(404, "Session not found")
    from backend.app.core.database import get_db
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT * FROM npc_relationships WHERE session_id = ? AND character_id = ?",
            (session_id, session["character_id"]),
        )
        return [dict(r) for r in await cursor.fetchall()]


# ── Health ──

@router.get("/health")
async def health_check():
    return {"status": "healthy", "version": "2.0.0"}
