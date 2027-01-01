import json
import random
from typing import Optional
from backend.app.core.database import get_db
from backend.app.services.game_engine import apply_damage, heal_character, gain_experience, add_gold, add_item, grant_achievement
from backend.app.utils.dice import roll_d20, roll_dice, calculate_stat_modifier, skill_check, combat_roll
from backend.app.utils.logger import logger


class CombatState:
    """Manages an active combat encounter."""

    def __init__(self, session_id: int, character: dict, enemy: dict):
        self.session_id = session_id
        self.character = character
        self.enemy = enemy
        self.round = 0
        self.log = []
        self.active = True

    def is_over(self) -> bool:
        return self.enemy["hp"] <= 0 or self.character["hp"] <= 0

    async def player_attack(self) -> dict:
        """Player attacks the enemy."""
        self.round += 1
        str_mod = calculate_stat_modifier(self.character["strength"])
        result = combat_roll(self.character["strength"], self.enemy.get("armor", 10))

        entry = {
            "round": self.round,
            "attacker": self.character["name"],
            "defender": self.enemy["name"],
            "action": "attack",
            "roll": result["roll"],
            "total": result["total"],
            "success": result["success"],
            "critical": result["critical"],
            "fumble": result["fumble"],
            "damage": result["damage"] if result["success"] else 0,
        }

        if result["success"]:
            self.enemy["hp"] = max(0, self.enemy["hp"] - result["damage"])
            entry["enemy_hp"] = self.enemy["hp"]
            if result["critical"]:
                entry["description"] = f"CRITICAL HIT! {self.character['name']} strikes {self.enemy['name']} for {result['damage']} damage!"
            else:
                entry["description"] = f"{self.character['name']} hits {self.enemy['name']} for {result['damage']} damage."
        else:
            entry["enemy_hp"] = self.enemy["hp"]
            if result["fumble"]:
                entry["description"] = f"FUMBLE! {self.character['name']}'s attack goes wildly off target!"
            else:
                entry["description"] = f"{self.character['name']}'s attack misses {self.enemy['name']}."

        self.log.append(entry)

        # Log to database
        await self._log_combat(entry)

        return entry

    async def enemy_attack(self) -> dict:
        """Enemy attacks the player."""
        enemy_str = self.enemy.get("strength", 12)
        player_armor = 10 + calculate_stat_modifier(self.character["dexterity"])
        result = combat_roll(enemy_str, player_armor)

        # Parse enemy damage dice if specified
        damage = result["damage"]
        damage_str = self.enemy.get("damage", "1d6")
        if result["success"] and damage_str:
            parts = damage_str.lower().split("d")
            if len(parts) == 2:
                num = int(parts[0])
                sides_bonus = parts[1].split("+")
                sides = int(sides_bonus[0])
                bonus = int(sides_bonus[1]) if len(sides_bonus) > 1 else 0
                _, roll_total = roll_dice(num, sides)
                damage = roll_total + bonus
                if result["critical"]:
                    _, crit_bonus = roll_dice(num, sides)
                    damage += crit_bonus
                damage = max(1, damage)

        entry = {
            "round": self.round,
            "attacker": self.enemy["name"],
            "defender": self.character["name"],
            "action": "attack",
            "roll": result["roll"],
            "total": result["total"],
            "success": result["success"],
            "critical": result["critical"],
            "damage": damage if result["success"] else 0,
        }

        if result["success"]:
            damage_result = await apply_damage(self.character["id"], damage)
            self.character["hp"] = damage_result["hp"]
            entry["player_hp"] = self.character["hp"]
            entry["description"] = f"{self.enemy['name']} hits {self.character['name']} for {damage} damage!"
            if result["critical"]:
                entry["description"] = f"CRITICAL HIT! " + entry["description"]
        else:
            entry["player_hp"] = self.character["hp"]
            entry["description"] = f"{self.enemy['name']}'s attack misses {self.character['name']}."

        self.log.append(entry)
        await self._log_combat(entry)

        return entry

    async def player_defend(self) -> dict:
        """Player takes a defensive stance, reducing incoming damage."""
        self.round += 1
        entry = {
            "round": self.round,
            "attacker": self.character["name"],
            "action": "defend",
            "description": f"{self.character['name']} takes a defensive stance, bracing for the enemy's attack.",
        }
        self.log.append(entry)
        await self._log_combat(entry)
        return entry

    async def player_spell(self, spell_name: str) -> dict:
        """Player casts a spell."""
        self.round += 1
        int_mod = calculate_stat_modifier(self.character["intelligence"])
        mp_cost = 3

        if self.character["mp"] < mp_cost:
            entry = {
                "round": self.round,
                "action": "spell_fail",
                "description": f"{self.character['name']} tries to cast {spell_name} but lacks the magical energy!",
            }
            self.log.append(entry)
            return entry

        # Deduct MP
        async with get_db() as db:
            await db.execute("UPDATE characters SET mp = mp - ? WHERE id = ?", (mp_cost, self.character["id"]))
            await db.commit()
        self.character["mp"] -= mp_cost

        # Spell attack roll
        check = skill_check(int_mod, self.enemy.get("armor", 10))
        _, base_damage = roll_dice(2, 6)
        damage = base_damage + int_mod

        entry = {
            "round": self.round,
            "attacker": self.character["name"],
            "defender": self.enemy["name"],
            "action": "spell",
            "spell": spell_name,
            "roll": check["roll"],
            "success": check["success"],
            "damage": damage if check["success"] else 0,
            "mp_cost": mp_cost,
            "mp_remaining": self.character["mp"],
        }

        if check["success"]:
            self.enemy["hp"] = max(0, self.enemy["hp"] - damage)
            entry["enemy_hp"] = self.enemy["hp"]
            entry["description"] = f"{self.character['name']} casts {spell_name}, dealing {damage} magical damage to {self.enemy['name']}!"
        else:
            entry["enemy_hp"] = self.enemy["hp"]
            entry["description"] = f"{self.character['name']} casts {spell_name} but {self.enemy['name']} resists the magic!"

        self.log.append(entry)
        await self._log_combat(entry)
        return entry

    async def attempt_flee(self) -> dict:
        """Player attempts to flee combat."""
        self.round += 1
        dex_mod = calculate_stat_modifier(self.character["dexterity"])
        check = skill_check(dex_mod, 12)

        entry = {
            "round": self.round,
            "action": "flee",
            "roll": check["roll"],
            "success": check["success"],
        }

        if check["success"]:
            self.active = False
            entry["description"] = f"{self.character['name']} successfully flees from {self.enemy['name']}!"
        else:
            entry["description"] = f"{self.character['name']} tries to flee but {self.enemy['name']} blocks the escape!"

        self.log.append(entry)
        await self._log_combat(entry)
        return entry

    async def resolve_victory(self, user_id: int) -> dict:
        """Handle combat victory rewards."""
        xp_reward = max(10, self.enemy.get("hp_max", 20) * 2 + self.round * 5)
        gold_reward = random.randint(5, max(10, self.enemy.get("hp_max", 20)))

        xp_result = await gain_experience(self.character["id"], xp_reward)
        await add_gold(self.character["id"], gold_reward)

        # Update kill count
        async with get_db() as db:
            await db.execute("UPDATE characters SET kills = kills + 1 WHERE id = ?", (self.character["id"],))
            await db.commit()

        # Check achievements
        achievements = []
        cursor_kills = None
        async with get_db() as db:
            cursor_kills = await db.execute("SELECT kills FROM characters WHERE id = ?", (self.character["id"],))
            row = await cursor_kills.fetchone()
            kills = row["kills"] if row else 0

        if kills == 1:
            ach = await grant_achievement(user_id, self.character["id"], "First Blood", "Defeated your first enemy", "⚔️")
            if ach:
                achievements.append(ach)
        if kills >= 10:
            ach = await grant_achievement(user_id, self.character["id"], "Warrior", "Defeated 10 enemies", "🗡️")
            if ach:
                achievements.append(ach)
        if kills >= 50:
            ach = await grant_achievement(user_id, self.character["id"], "Slayer", "Defeated 50 enemies", "💀")
            if ach:
                achievements.append(ach)

        return {
            "victory": True,
            "enemy": self.enemy["name"],
            "xp_gained": xp_reward,
            "gold_gained": gold_reward,
            "leveled_up": xp_result["leveled_up"],
            "new_level": xp_result["level"],
            "achievements": achievements,
            "rounds": self.round,
        }

    async def resolve_defeat(self, user_id: int, username: str) -> dict:
        """Handle character death."""
        async with get_db() as db:
            cursor = await db.execute("SELECT * FROM characters WHERE id = ?", (self.character["id"],))
            char = dict(await cursor.fetchone())

        # Add to leaderboard
        score = char["level"] * 100 + char["kills"] * 10 + char["quests_completed"] * 50
        from backend.app.services.game_engine import add_to_leaderboard
        await add_to_leaderboard(
            user_id, char["name"], username, score, char["level"],
            char["quests_completed"], char["kills"], f"Slain by {self.enemy['name']}"
        )

        # End active sessions for this character
        await db.execute(
            "UPDATE game_sessions SET status = 'character_died' WHERE character_id = ? AND status = 'active'",
            (self.character["id"],),
        )
        await db.commit()

        return {
            "victory": False,
            "enemy": self.enemy["name"],
            "cause_of_death": f"Slain by {self.enemy['name']}",
            "final_score": score,
            "final_level": char["level"],
            "total_kills": char["kills"],
        }

    async def _log_combat(self, entry: dict):
        async with get_db() as db:
            await db.execute(
                """INSERT INTO combat_log (session_id, character_id, attacker, defender, action, damage, result)
                   VALUES (?,?,?,?,?,?,?)""",
                (self.session_id, self.character["id"],
                 entry.get("attacker", ""), entry.get("defender", ""),
                 entry.get("action", ""), entry.get("damage", 0),
                 json.dumps(entry)),
            )
            await db.commit()


# Active combat sessions stored in memory (keyed by session_id)
_active_combats: dict[int, CombatState] = {}


def get_combat(session_id: int) -> Optional[CombatState]:
    return _active_combats.get(session_id)


def start_combat(session_id: int, character: dict, enemy: dict) -> CombatState:
    enemy.setdefault("hp_max", enemy["hp"])
    enemy.setdefault("armor", 10)
    enemy.setdefault("strength", 12)
    enemy.setdefault("damage", "1d6+2")
    combat = CombatState(session_id, character, enemy)
    _active_combats[session_id] = combat
    return combat


def end_combat(session_id: int):
    _active_combats.pop(session_id, None)
