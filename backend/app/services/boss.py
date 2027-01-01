"""Boss encounter system — unique bosses with phases, mechanics, and loot tables."""
import random
from backend.app.utils.dice import roll_d20, combat_roll, calculate_stat_modifier


BOSS_TEMPLATES = {
    # Fantasy
    "dragon_lord": {
        "name": "Aldraxxis the Dragon Lord",
        "genre": "fantasy",
        "base_hp": 200,
        "base_attack": 18,
        "base_defense": 14,
        "phases": 3,
        "xp_reward": 500,
        "gold_reward": 300,
        "abilities": [
            {"name": "Fire Breath", "damage": 25, "type": "aoe", "phase_min": 1, "chance": 0.3},
            {"name": "Tail Sweep", "damage": 15, "type": "single", "phase_min": 1, "chance": 0.4},
            {"name": "Dragon Rage", "damage": 35, "type": "single", "phase_min": 2, "chance": 0.3},
            {"name": "Inferno Storm", "damage": 20, "type": "aoe", "effect": "burn", "phase_min": 3, "chance": 0.5},
        ],
        "phase_transitions": {
            2: "Aldraxxis roars — scales crack and glow with inner fire!",
            3: "The dragon takes flight, raining hellfire from above!",
        },
        "loot_table": [
            {"name": "Dragon Fang Blade", "type": "weapon", "rarity": "legendary", "value": 500,
             "stats_bonus": {"strength": 5, "dexterity": 2}, "chance": 0.3},
            {"name": "Dragonscale Shield", "type": "armor", "rarity": "epic", "value": 350,
             "stats_bonus": {"constitution": 4}, "chance": 0.5},
            {"name": "Dragon Scale", "type": "material", "rarity": "rare", "value": 100,
             "stats_bonus": {}, "chance": 1.0, "quantity": 3},
        ],
    },
    "lich_king": {
        "name": "Morvathis the Undying",
        "genre": "fantasy",
        "base_hp": 160,
        "base_attack": 20,
        "base_defense": 10,
        "phases": 3,
        "xp_reward": 450,
        "gold_reward": 250,
        "abilities": [
            {"name": "Soul Drain", "damage": 20, "type": "single", "heal_self": 10, "phase_min": 1, "chance": 0.4},
            {"name": "Necrotic Bolt", "damage": 18, "type": "single", "effect": "poison", "phase_min": 1, "chance": 0.3},
            {"name": "Summon Undead", "damage": 0, "type": "summon", "summon_hp": 30, "phase_min": 2, "chance": 0.3},
            {"name": "Death Nova", "damage": 30, "type": "aoe", "phase_min": 3, "chance": 0.4},
        ],
        "phase_transitions": {
            2: "The lich's phylactery pulses — undead rise from the ground!",
            3: "Dark energy engulfs the chamber — Morvathis channels forbidden magic!",
        },
        "loot_table": [
            {"name": "Staff of Undeath", "type": "weapon", "rarity": "legendary", "value": 480,
             "stats_bonus": {"intelligence": 5, "wisdom": 3}, "chance": 0.3},
            {"name": "Lich's Robes", "type": "armor", "rarity": "epic", "value": 300,
             "stats_bonus": {"intelligence": 3, "constitution": 2}, "chance": 0.5},
        ],
    },
    # Sci-fi
    "mech_titan": {
        "name": "TITAN-X Warmachine",
        "genre": "sci-fi",
        "base_hp": 250,
        "base_attack": 16,
        "base_defense": 18,
        "phases": 3,
        "xp_reward": 550,
        "gold_reward": 400,
        "abilities": [
            {"name": "Plasma Cannon", "damage": 22, "type": "single", "phase_min": 1, "chance": 0.4},
            {"name": "Missile Barrage", "damage": 15, "type": "aoe", "phase_min": 1, "chance": 0.3},
            {"name": "Shield Overcharge", "damage": 0, "type": "buff", "shield": 30, "phase_min": 2, "chance": 0.3},
            {"name": "Core Meltdown", "damage": 40, "type": "aoe", "phase_min": 3, "chance": 0.4},
        ],
        "phase_transitions": {
            2: "Warning klaxons blare — TITAN-X activates secondary weapon systems!",
            3: "The mech's core destabilizes — overloading all systems!",
        },
        "loot_table": [
            {"name": "Plasma Rifle", "type": "weapon", "rarity": "legendary", "value": 550,
             "stats_bonus": {"dexterity": 4, "intelligence": 3}, "chance": 0.3},
            {"name": "Titan Plating", "type": "armor", "rarity": "epic", "value": 400,
             "stats_bonus": {"constitution": 5}, "chance": 0.5},
        ],
    },
    # Horror
    "eldritch_horror": {
        "name": "Yog-Naleth, the Dreamer",
        "genre": "horror",
        "base_hp": 180,
        "base_attack": 22,
        "base_defense": 12,
        "phases": 3,
        "xp_reward": 500,
        "gold_reward": 200,
        "abilities": [
            {"name": "Maddening Gaze", "damage": 10, "type": "single", "effect": "confuse", "phase_min": 1, "chance": 0.4},
            {"name": "Tentacle Slam", "damage": 20, "type": "single", "phase_min": 1, "chance": 0.3},
            {"name": "Psychic Scream", "damage": 25, "type": "aoe", "effect": "stun", "phase_min": 2, "chance": 0.3},
            {"name": "Void Collapse", "damage": 35, "type": "aoe", "phase_min": 3, "chance": 0.4},
        ],
        "phase_transitions": {
            2: "Reality warps — the air itself screams!",
            3: "The veil between worlds tears open!",
        },
        "loot_table": [
            {"name": "Eldritch Tome", "type": "weapon", "rarity": "legendary", "value": 450,
             "stats_bonus": {"intelligence": 6, "wisdom": -2}, "chance": 0.3},
            {"name": "Void Amulet", "type": "accessory", "rarity": "epic", "value": 350,
             "stats_bonus": {"wisdom": 4, "charisma": 2}, "chance": 0.5},
        ],
    },
    # Generic scaling boss
    "dungeon_guardian": {
        "name": "The Guardian",
        "genre": "any",
        "base_hp": 150,
        "base_attack": 15,
        "base_defense": 12,
        "phases": 2,
        "xp_reward": 300,
        "gold_reward": 150,
        "abilities": [
            {"name": "Power Strike", "damage": 20, "type": "single", "phase_min": 1, "chance": 0.4},
            {"name": "Shockwave", "damage": 12, "type": "aoe", "phase_min": 1, "chance": 0.3},
            {"name": "Enrage", "damage": 30, "type": "single", "phase_min": 2, "chance": 0.4},
        ],
        "phase_transitions": {
            2: "The Guardian's eyes glow crimson — it enters a berserker rage!",
        },
        "loot_table": [
            {"name": "Guardian's Blade", "type": "weapon", "rarity": "rare", "value": 200,
             "stats_bonus": {"strength": 3}, "chance": 0.4},
            {"name": "Guardian's Shield", "type": "armor", "rarity": "rare", "value": 180,
             "stats_bonus": {"constitution": 3}, "chance": 0.4},
        ],
    },
}


class BossEncounter:
    """Manages a multi-phase boss fight."""

    def __init__(self, boss_key: str, player_level: int = 1, difficulty: str = "normal"):
        if boss_key not in BOSS_TEMPLATES:
            raise ValueError(f"Unknown boss: {boss_key}")

        template = BOSS_TEMPLATES[boss_key]
        scale = 1.0 + (player_level - 1) * 0.1
        diff_scale = {"easy": 0.7, "normal": 1.0, "hard": 1.4, "nightmare": 2.0}.get(difficulty, 1.0)
        total_scale = scale * diff_scale

        self.key = boss_key
        self.name = template["name"]
        self.max_hp = int(template["base_hp"] * total_scale)
        self.hp = self.max_hp
        self.attack = int(template["base_attack"] * total_scale)
        self.defense = int(template["base_defense"] * total_scale)
        self.current_phase = 1
        self.total_phases = template["phases"]
        self.abilities = template["abilities"]
        self.phase_transitions = template.get("phase_transitions", {})
        self.xp_reward = int(template["xp_reward"] * total_scale)
        self.gold_reward = int(template["gold_reward"] * total_scale)
        self.loot_table = template["loot_table"]
        self.summons: list[dict] = []
        self.round_count = 0

    def get_phase(self) -> int:
        hp_pct = self.hp / self.max_hp
        thresholds = [1.0 - i / self.total_phases for i in range(1, self.total_phases)]
        phase = 1
        for i, t in enumerate(thresholds):
            if hp_pct <= t:
                phase = i + 2
        return min(phase, self.total_phases)

    def check_phase_transition(self) -> str | None:
        new_phase = self.get_phase()
        if new_phase > self.current_phase:
            self.current_phase = new_phase
            return self.phase_transitions.get(new_phase)
        return None

    def choose_ability(self) -> dict | None:
        available = [a for a in self.abilities if a["phase_min"] <= self.current_phase]
        if not available:
            return None
        for ability in available:
            if random.random() < ability["chance"]:
                return ability
        return random.choice(available)

    def boss_turn(self, player_stats: dict) -> dict:
        """Execute the boss's turn. Returns action result."""
        self.round_count += 1
        events = []

        # Phase check
        transition = self.check_phase_transition()
        if transition:
            events.append({"type": "phase_transition", "phase": self.current_phase, "description": transition})

        # Choose ability
        ability = self.choose_ability()
        if ability:
            result = {"type": "boss_ability", "ability": ability["name"]}

            if ability["type"] == "summon":
                summon = {"name": "Minion", "hp": ability.get("summon_hp", 20), "attack": self.attack // 2}
                self.summons.append(summon)
                result["description"] = f"{self.name} summons a {summon['name']}!"
                result["damage"] = 0
            else:
                # Roll damage
                base_dmg = ability["damage"]
                variance = random.randint(-3, 5)
                damage = max(1, base_dmg + variance)
                result["damage"] = damage
                result["description"] = f"{self.name} uses {ability['name']} for {damage} damage!"

                if ability.get("effect"):
                    result["status_effect"] = ability["effect"]
                    result["description"] += f" ({ability['effect'].title()} applied!)"

                if ability.get("heal_self"):
                    heal = ability["heal_self"]
                    self.hp = min(self.max_hp, self.hp + heal)
                    result["boss_heal"] = heal
                    result["description"] += f" {self.name} heals for {heal} HP!"

            events.append(result)
        else:
            # Basic attack
            hit_roll = roll_d20()
            damage = max(1, self.attack - player_stats.get("defense", 0) + random.randint(-2, 4))
            events.append({
                "type": "boss_attack",
                "roll": hit_roll,
                "damage": damage,
                "description": f"{self.name} attacks for {damage} damage!",
            })

        # Summon attacks
        for summon in self.summons:
            if summon["hp"] > 0:
                s_dmg = max(1, summon["attack"] + random.randint(-2, 2))
                events.append({
                    "type": "summon_attack",
                    "name": summon["name"],
                    "damage": s_dmg,
                    "description": f"{summon['name']} attacks for {s_dmg} damage!",
                })

        return {
            "boss_hp": self.hp,
            "boss_max_hp": self.max_hp,
            "phase": self.current_phase,
            "round": self.round_count,
            "events": events,
        }

    def take_damage(self, damage: int) -> dict:
        self.hp = max(0, self.hp - damage)
        return {
            "damage_dealt": damage,
            "boss_hp": self.hp,
            "boss_max_hp": self.max_hp,
            "defeated": self.hp <= 0,
        }

    def roll_loot(self) -> list:
        drops = []
        for item in self.loot_table:
            if random.random() < item["chance"]:
                drops.append({
                    "name": item["name"],
                    "type": item["type"],
                    "rarity": item["rarity"],
                    "value": item["value"],
                    "stats_bonus": item.get("stats_bonus", {}),
                    "quantity": item.get("quantity", 1),
                })
        return drops

    def get_state(self) -> dict:
        return {
            "key": self.key,
            "name": self.name,
            "hp": self.hp,
            "max_hp": self.max_hp,
            "phase": self.current_phase,
            "total_phases": self.total_phases,
            "round": self.round_count,
            "summons": [s for s in self.summons if s["hp"] > 0],
        }


def get_boss_for_genre(genre: str) -> str | None:
    """Get a suitable boss key for the given genre."""
    genre_map = {
        "fantasy": ["dragon_lord", "lich_king"],
        "sci-fi": ["mech_titan"],
        "horror": ["eldritch_horror"],
    }
    candidates = genre_map.get(genre, ["dungeon_guardian"])
    return random.choice(candidates)


_active_bosses: dict[int, BossEncounter] = {}


def start_boss_fight(session_id: int, boss_key: str, player_level: int, difficulty: str) -> BossEncounter:
    boss = BossEncounter(boss_key, player_level, difficulty)
    _active_bosses[session_id] = boss
    return boss


def get_active_boss(session_id: int) -> BossEncounter | None:
    return _active_bosses.get(session_id)


def end_boss_fight(session_id: int):
    _active_bosses.pop(session_id, None)
