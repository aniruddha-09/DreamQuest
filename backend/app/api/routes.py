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
