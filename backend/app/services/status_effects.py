"""Status effects system — poison, stun, burn, freeze, bleed, charm, sleep, confuse."""
import json
import random
from backend.app.core.database import get_db
from backend.app.utils.logger import logger


STATUS_EFFECTS = {
    "poison": {"name": "Poison", "icon": "🟢", "damage_per_round": 3, "duration": 3, "description": "Takes damage each round"},
    "burn": {"name": "Burn", "icon": "🔥", "damage_per_round": 4, "duration": 2, "description": "On fire — takes damage each round"},
    "bleed": {"name": "Bleed", "icon": "🩸", "damage_per_round": 2, "duration": 4, "description": "Bleeding — takes damage each round"},
    "stun": {"name": "Stun", "icon": "⚡", "skip_turn": True, "duration": 1, "description": "Cannot act this round"},
    "freeze": {"name": "Freeze", "icon": "❄️", "skip_turn": True, "duration": 1, "dex_penalty": -3, "description": "Frozen — cannot act, DEX reduced"},
    "charm": {"name": "Charm", "icon": "💕", "skip_turn": True, "duration": 1, "description": "Charmed — skips their turn"},
    "sleep": {"name": "Sleep", "icon": "💤", "skip_turn": True, "duration": 2, "break_on_damage": True, "description": "Asleep — wakes on damage"},
    "confuse": {"name": "Confuse", "icon": "🌀", "hit_chance_penalty": 0.3, "duration": 2, "description": "Confused — 30% chance to miss or hit self"},
    "shield": {"name": "Shield", "icon": "🛡️", "absorb": 0, "duration": 3, "description": "Absorbs incoming damage"},
    "regen": {"name": "Regeneration", "icon": "💚", "heal_per_round": 5, "duration": 3, "description": "Heals each round"},
    "strength_up": {"name": "Strength Up", "icon": "💪", "stat_bonus": {"strength": 3}, "duration": 3, "description": "+3 STR"},
    "defense_up": {"name": "Defense Up", "icon": "🛡️", "armor_bonus": 3, "duration": 3, "description": "+3 Armor"},
    "haste": {"name": "Haste", "icon": "⚡", "extra_action": True, "duration": 2, "description": "Extra action each round"},
}


class StatusTracker:
    """Track active status effects for a combat participant."""

    def __init__(self, name: str):
        self.name = name
        self.effects: dict[str, dict] = {}  # effect_key -> {remaining, source, ...}

    def apply_effect(self, effect_key: str, source: str = "", duration_override: int = None) -> dict:
        """Apply a status effect."""
        if effect_key not in STATUS_EFFECTS:
            return {"applied": False, "reason": "unknown effect"}

        template = STATUS_EFFECTS[effect_key]
        duration = duration_override or template["duration"]

        self.effects[effect_key] = {
            "key": effect_key,
            "remaining": duration,
            "source": source,
            **{k: v for k, v in template.items() if k != "duration"},
        }

        return {
            "applied": True,
            "effect": effect_key,
            "name": template["name"],
            "icon": template["icon"],
            "duration": duration,
            "description": f"{self.name} is affected by {template['name']}!",
        }

    def remove_effect(self, effect_key: str):
        self.effects.pop(effect_key, None)

    def process_round_start(self) -> list:
        """Process all active effects at the start of a round. Returns list of events."""
        events = []
        expired = []

        for key, effect in self.effects.items():
            # DoT damage
            dmg = effect.get("damage_per_round", 0)
            if dmg > 0:
                events.append({
                    "type": "dot_damage",
                    "effect": key,
                    "damage": dmg,
                    "description": f"{self.name} takes {dmg} {effect['name']} damage!",
                    "icon": effect.get("icon", ""),
                })

            # HoT healing
            heal = effect.get("heal_per_round", 0)
            if heal > 0:
                events.append({
                    "type": "hot_heal",
                    "effect": key,
                    "heal": heal,
                    "description": f"{self.name} regenerates {heal} HP",
                    "icon": effect.get("icon", ""),
                })

            # Decrement duration
            effect["remaining"] -= 1
            if effect["remaining"] <= 0:
                expired.append(key)
                events.append({
                    "type": "expired",
                    "effect": key,
                    "description": f"{effect['name']} has worn off from {self.name}",
                })

        for k in expired:
            del self.effects[k]

        return events

    def can_act(self) -> tuple[bool, str]:
        """Check if this participant can act (not stunned/frozen/charmed/sleeping)."""
        for key, effect in self.effects.items():
            if effect.get("skip_turn"):
                return False, f"{self.name} is {effect['name'].lower()} and cannot act!"
        return True, ""

    def is_confused(self) -> bool:
        return "confuse" in self.effects

    def get_hit_penalty(self) -> float:
        penalty = 0.0
        for effect in self.effects.values():
            penalty += effect.get("hit_chance_penalty", 0.0)
        return penalty

    def get_armor_bonus(self) -> int:
        bonus = 0
        for effect in self.effects.values():
            bonus += effect.get("armor_bonus", 0)
        return bonus

    def get_stat_bonuses(self) -> dict:
        bonuses = {}
        for effect in self.effects.values():
            for stat, val in effect.get("stat_bonus", {}).items():
                bonuses[stat] = bonuses.get(stat, 0) + val
        return bonuses

    def get_shield_absorb(self) -> int:
        return sum(e.get("absorb", 0) for e in self.effects.values() if e.get("key") == "shield")

    def absorb_damage(self, damage: int) -> tuple[int, int]:
        """Shield absorbs damage. Returns (damage_taken, absorbed)."""
        if "shield" not in self.effects:
            return damage, 0
        shield = self.effects["shield"]
        absorbed = min(damage, shield.get("absorb", 0))
        shield["absorb"] = shield.get("absorb", 0) - absorbed
        if shield["absorb"] <= 0:
            del self.effects["shield"]
        return damage - absorbed, absorbed

    def break_sleep_on_damage(self):
        if "sleep" in self.effects and self.effects["sleep"].get("break_on_damage"):
            del self.effects["sleep"]
            return True
        return False

    def get_active_effects(self) -> list:
        return [
            {"key": k, "name": v["name"], "icon": v.get("icon", ""), "remaining": v["remaining"]}
            for k, v in self.effects.items()
        ]

    def has_effect(self, key: str) -> bool:
        return key in self.effects


ENVIRONMENTAL_HAZARDS = {
    "lava_floor": {"effect": "burn", "chance": 0.4, "description": "The ground glows with molten heat!"},
    "poison_swamp": {"effect": "poison", "chance": 0.5, "description": "Toxic vapors rise from the swamp!"},
    "ice_cavern": {"effect": "freeze", "chance": 0.3, "description": "Freezing winds blast through the cavern!"},
    "thorn_thicket": {"effect": "bleed", "chance": 0.4, "description": "Sharp thorns tear at exposed flesh!"},
    "enchanted_fog": {"effect": "confuse", "chance": 0.35, "description": "A disorienting magical fog fills the air!"},
    "ancient_curse": {"effect": "stun", "chance": 0.25, "description": "An ancient curse pulses through the area!"},
}


def check_environmental_hazard(hazard_key: str) -> dict | None:
    """Check if an environmental hazard triggers."""
    if hazard_key not in ENVIRONMENTAL_HAZARDS:
        return None
    hazard = ENVIRONMENTAL_HAZARDS[hazard_key]
    if random.random() < hazard["chance"]:
        return {"triggered": True, "effect": hazard["effect"], "description": hazard["description"]}
    return None
