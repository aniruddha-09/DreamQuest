"""Weather and day/night cycle system — affects combat, exploration, and narrative."""
import json
import random
from backend.app.core.database import get_db
from backend.app.utils.logger import logger


WEATHER_TYPES = {
    "clear": {"name": "Clear Skies", "icon": "☀️", "effects": {}, "description": "A beautiful day for adventuring"},
    "cloudy": {"name": "Overcast", "icon": "☁️", "effects": {}, "description": "Grey clouds blanket the sky"},
    "rain": {"name": "Rain", "icon": "🌧️", "effects": {"dex_penalty": -1, "fire_penalty": -2}, "description": "A steady rain soaks everything"},
    "storm": {"name": "Thunderstorm", "icon": "⛈️", "effects": {"dex_penalty": -2, "fire_penalty": -3, "encounter_bonus": 0.1}, "description": "Thunder rumbles and lightning splits the sky"},
    "snow": {"name": "Snowfall", "icon": "🌨️", "effects": {"dex_penalty": -1, "movement_penalty": True}, "description": "Snowflakes drift down silently"},
    "blizzard": {"name": "Blizzard", "icon": "❄️", "effects": {"dex_penalty": -3, "movement_penalty": True, "visibility": "low"}, "description": "A blinding blizzard howls around you"},
    "fog": {"name": "Dense Fog", "icon": "🌫️", "effects": {"visibility": "low", "encounter_bonus": 0.15}, "description": "Thick fog limits visibility to arm's length"},
    "heat_wave": {"name": "Heat Wave", "icon": "🔥", "effects": {"con_penalty": -1, "fire_bonus": 2}, "description": "Oppressive heat bears down"},
    "magical_aurora": {"name": "Magical Aurora", "icon": "✨", "effects": {"magic_bonus": 2, "int_bonus": 1}, "description": "Shimmering magical lights dance across the sky"},
    "blood_moon": {"name": "Blood Moon", "icon": "🌑", "effects": {"encounter_bonus": 0.3, "enemy_buff": 1.2, "loot_bonus": 1.3}, "description": "A crimson moon rises — dark creatures stir"},
}

TIME_PERIODS = {
    "dawn": {"name": "Dawn", "icon": "🌅", "hour_range": (5, 8), "effects": {"visibility": "medium"}},
    "morning": {"name": "Morning", "icon": "🌤️", "hour_range": (8, 12), "effects": {}},
    "afternoon": {"name": "Afternoon", "icon": "☀️", "hour_range": (12, 17), "effects": {}},
    "evening": {"name": "Evening", "icon": "🌆", "hour_range": (17, 20), "effects": {"visibility": "medium"}},
    "night": {"name": "Night", "icon": "🌙", "hour_range": (20, 5), "effects": {"visibility": "low", "encounter_bonus": 0.1}},
}

WEATHER_TRANSITIONS = {
    "clear": ["clear", "clear", "cloudy", "heat_wave"],
    "cloudy": ["clear", "cloudy", "rain", "fog"],
    "rain": ["cloudy", "rain", "storm", "fog"],
    "storm": ["rain", "cloudy", "storm"],
    "snow": ["snow", "cloudy", "blizzard"],
    "blizzard": ["snow", "snow", "blizzard"],
    "fog": ["clear", "cloudy", "fog"],
    "heat_wave": ["clear", "heat_wave", "cloudy"],
    "magical_aurora": ["clear", "clear", "magical_aurora"],
    "blood_moon": ["clear", "cloudy", "fog"],
}


async def get_weather(session_id: int) -> dict:
    """Get current weather and time for a session."""
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT value FROM world_state WHERE session_id = ? AND key = 'weather'",
            (session_id,),
        )
        row = await cursor.fetchone()

    if row:
        return json.loads(row["value"])

    # Initialize with clear weather, morning
    state = {"weather": "clear", "time_period": "morning", "game_hour": 9, "day": 1}
    await set_weather(session_id, state)
    return state


async def set_weather(session_id: int, state: dict):
    async with get_db() as db:
        await db.execute(
            "INSERT OR REPLACE INTO world_state (session_id, key, value) VALUES (?, 'weather', ?)",
            (session_id, json.dumps(state)),
        )
        await db.commit()


async def advance_time(session_id: int, hours: int = 1) -> dict:
    """Advance the game clock and potentially change weather."""
    state = await get_weather(session_id)
    new_hour = (state["game_hour"] + hours) % 24
    new_day = state["day"] + ((state["game_hour"] + hours) // 24)

    # Determine time period
    time_period = "night"
    for period_key, period in TIME_PERIODS.items():
        start, end = period["hour_range"]
        if start <= end:
            if start <= new_hour < end:
                time_period = period_key
                break
        else:  # Wraps midnight
            if new_hour >= start or new_hour < end:
                time_period = period_key
                break

    # Weather transition every 4-6 hours
    new_weather = state["weather"]
    if hours >= 4 or random.random() < 0.25:
        transitions = WEATHER_TRANSITIONS.get(state["weather"], ["clear"])
        new_weather = random.choice(transitions)
        # Blood moon is rare (only at night)
        if time_period == "night" and random.random() < 0.05:
            new_weather = "blood_moon"
        # Aurora only at night
        if time_period == "night" and new_weather == "clear" and random.random() < 0.1:
            new_weather = "magical_aurora"

    new_state = {
        "weather": new_weather,
        "time_period": time_period,
        "game_hour": new_hour,
        "day": new_day,
    }
    await set_weather(session_id, new_state)

    weather_info = WEATHER_TYPES.get(new_weather, WEATHER_TYPES["clear"])
    time_info = TIME_PERIODS.get(time_period, TIME_PERIODS["morning"])

    return {
        **new_state,
        "weather_name": weather_info["name"],
        "weather_icon": weather_info["icon"],
        "weather_description": weather_info["description"],
        "weather_effects": weather_info["effects"],
        "time_name": time_info["name"],
        "time_icon": time_info["icon"],
        "time_effects": time_info["effects"],
    }


def get_combined_effects(weather_key: str, time_key: str) -> dict:
    """Combine weather and time effects for combat/exploration modifiers."""
    effects = {}
    weather = WEATHER_TYPES.get(weather_key, {})
    time_p = TIME_PERIODS.get(time_key, {})

    for source in [weather.get("effects", {}), time_p.get("effects", {})]:
        for k, v in source.items():
            if isinstance(v, (int, float)) and k in effects:
                effects[k] = effects[k] + v
            else:
                effects[k] = v
    return effects
