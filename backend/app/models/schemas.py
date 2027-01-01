from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


# Auth
class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=30)
    email: str
    password: str = Field(min_length=6)

class LoginRequest(BaseModel):
    username: str
    password: str

class AuthResponse(BaseModel):
    access_token: str
    user: dict

class UserResponse(BaseModel):
    id: int
    username: str
    email: str


# Character
class CharacterCreate(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    race: str = "Human"
    char_class: str = "Adventurer"
    backstory: str = ""
    personality: str = ""

class CharacterResponse(BaseModel):
    id: int
    name: str
    race: str
    char_class: str
    level: int
    experience: int
    hp: int
    max_hp: int
    mp: int
    max_mp: int
    strength: int
    dexterity: int
    intelligence: int
    wisdom: int
    constitution: int
    charisma: int
    gold: int
    backstory: str
    personality: str
    alive: bool
    kills: int
    quests_completed: int

class CharacterUpdate(BaseModel):
    name: Optional[str] = None
    backstory: Optional[str] = None
    personality: Optional[str] = None


# Game Session
class SessionCreate(BaseModel):
    character_id: int
    genre: str = "fantasy"
    difficulty: str = "normal"
    world_setting: str = ""
    title: str = "New Adventure"

class SessionResponse(BaseModel):
    id: int
    character_id: int
    title: str
    genre: str
    difficulty: str
    world_setting: str
    current_location: str
    current_quest: str
    turn_count: int
    status: str
    created_at: str
    updated_at: str


# Game Actions
class PlayerAction(BaseModel):
    action: str
    action_type: str = "free"  # free, choice, combat, skill_check, dialogue, explore, rest, use_item
    target: Optional[str] = None
    item_id: Optional[int] = None

class NarrativeResponse(BaseModel):
    id: int
    turn_number: int
    entry_type: str
    speaker: str
    content: str
    choices: list
    roll_result: str
    metadata: dict

class CombatAction(BaseModel):
    action: str  # attack, defend, spell, flee, use_item
    target: Optional[str] = None
    spell_name: Optional[str] = None
    item_id: Optional[int] = None


# Inventory
class ItemResponse(BaseModel):
    id: int
    item_name: str
    item_type: str
    description: str
    quantity: int
    equipped: bool
    stats_bonus: dict
    rarity: str
    value: int


# Leaderboard
class LeaderboardEntry(BaseModel):
    character_name: str
    username: str
    score: int
    level: int
    quests_completed: int
    kills: int
    cause_of_death: str

class AchievementResponse(BaseModel):
    name: str
    description: str
    icon: str
    earned_at: str


# World
class WorldStateResponse(BaseModel):
    key: str
    value: str
    category: str


# Streaming
class StreamEvent(BaseModel):
    event: str
    data: dict


# ── Enhancement Schemas ──

# Skill Tree
class SkillUnlockRequest(BaseModel):
    skill_key: str

class SkillResponse(BaseModel):
    key: str
    name: str
    tier: int
    description: str
    mp_cost: int
    unlocked: bool


# Crafting
class CraftRequest(BaseModel):
    recipe_key: str

class RecipeResponse(BaseModel):
    key: str
    name: str
    type: str
    description: str
    rarity: str
    ingredients: dict


# Side Quests
class QuestResponse(BaseModel):
    id: int
    key: str
    name: str
    description: str
    type: str
    objective: str
    target_count: int
    current_count: int
    xp_reward: int
    gold_reward: int
    status: str


# Map & Travel
class TravelRequest(BaseModel):
    target_region: str

class MapRegionResponse(BaseModel):
    id: str
    name: str
    type: str
    x: int
    y: int
    description: str
    explored: bool
    connections: list


# Weather
class WeatherResponse(BaseModel):
    weather: str
    weather_name: str
    weather_icon: str
    weather_description: str
    time_period: str
    time_name: str
    time_icon: str
    game_hour: int
    day: int


# Guild
class GuildCreate(BaseModel):
    name: str = Field(min_length=3, max_length=30)
    description: str = ""
    emblem: str = "shield"

class GuildResponse(BaseModel):
    id: int
    name: str
    description: str
    emblem: str
    leader_user_id: int
    gold_bank: int
    level: int
    members: list

class GuildContribute(BaseModel):
    gold: int = Field(gt=0)


# Trading
class TradeOfferCreate(BaseModel):
    to_user_id: int
    to_character_id: int
    offered_items: List[int] = []
    offered_gold: int = 0
    requested_items: List[int] = []
    requested_gold: int = 0


# Lore
class LoreEntryResponse(BaseModel):
    lore_key: str
    category: str
    title: str
    content: str


# Analytics
class AnalyticsResponse(BaseModel):
    total_sessions: int
    total_characters: int
    total_achievements: int
    combat_wins: int
    combat_losses: int
    win_rate: float
    event_counts: dict


# Character Export/Import
class CharacterExport(BaseModel):
    version: str
    character: dict
    inventory: list
    achievements: list

class CharacterImportRequest(BaseModel):
    export_data: dict


# NPC Reputation
class NPCRelationship(BaseModel):
    npc_name: str
    reputation: int
    interactions: int
