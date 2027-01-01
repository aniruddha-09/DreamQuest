import aiosqlite
import os
from contextlib import asynccontextmanager
from app.core.config import settings


@asynccontextmanager
async def get_db():
    db = await aiosqlite.connect(settings.database_url)
    db.row_factory = aiosqlite.Row
    try:
        yield db
    finally:
        await db.close()


async def init_db():
    async with get_db() as db:
        await db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS characters (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                race TEXT NOT NULL DEFAULT 'Human',
                char_class TEXT NOT NULL DEFAULT 'Adventurer',
                level INTEGER DEFAULT 1,
                experience INTEGER DEFAULT 0,
                hp INTEGER DEFAULT 100,
                max_hp INTEGER DEFAULT 100,
                mp INTEGER DEFAULT 50,
                max_mp INTEGER DEFAULT 50,
                strength INTEGER DEFAULT 10,
                dexterity INTEGER DEFAULT 10,
                intelligence INTEGER DEFAULT 10,
                wisdom INTEGER DEFAULT 10,
                constitution INTEGER DEFAULT 10,
                charisma INTEGER DEFAULT 10,
                gold INTEGER DEFAULT 50,
                backstory TEXT DEFAULT '',
                personality TEXT DEFAULT '',
                alive INTEGER DEFAULT 1,
                kills INTEGER DEFAULT 0,
                quests_completed INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS game_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                character_id INTEGER NOT NULL,
                title TEXT DEFAULT 'New Adventure',
                genre TEXT DEFAULT 'fantasy',
                difficulty TEXT DEFAULT 'normal',
                world_setting TEXT DEFAULT '',
                current_location TEXT DEFAULT 'Starting Village',
                current_quest TEXT DEFAULT '',
                turn_count INTEGER DEFAULT 0,
                status TEXT DEFAULT 'active',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (character_id) REFERENCES characters(id)
            );

            CREATE TABLE IF NOT EXISTS narrative_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                turn_number INTEGER NOT NULL,
                entry_type TEXT NOT NULL,
                speaker TEXT DEFAULT '',
                content TEXT NOT NULL,
                choices TEXT DEFAULT '[]',
                roll_result TEXT DEFAULT '',
                metadata TEXT DEFAULT '{}',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES game_sessions(id)
            );

            CREATE TABLE IF NOT EXISTS inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                character_id INTEGER NOT NULL,
                item_name TEXT NOT NULL,
                item_type TEXT NOT NULL DEFAULT 'misc',
                description TEXT DEFAULT '',
                quantity INTEGER DEFAULT 1,
                equipped INTEGER DEFAULT 0,
                stats_bonus TEXT DEFAULT '{}',
                rarity TEXT DEFAULT 'common',
                value INTEGER DEFAULT 0,
                FOREIGN KEY (character_id) REFERENCES characters(id)
            );

            CREATE TABLE IF NOT EXISTS combat_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                turn_number INTEGER NOT NULL,
                attacker TEXT NOT NULL,
                defender TEXT NOT NULL,
                action TEXT NOT NULL,
                damage INTEGER DEFAULT 0,
                result TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES game_sessions(id)
            );

            CREATE TABLE IF NOT EXISTS world_state (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                key TEXT NOT NULL,
                value TEXT NOT NULL,
                category TEXT DEFAULT 'general',
                FOREIGN KEY (session_id) REFERENCES game_sessions(id),
                UNIQUE(session_id, key)
            );

            CREATE TABLE IF NOT EXISTS achievements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                description TEXT NOT NULL,
                icon TEXT DEFAULT '🏆',
                earned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id),
                UNIQUE(user_id, name)
            );

            CREATE TABLE IF NOT EXISTS leaderboard (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                character_name TEXT NOT NULL,
                score INTEGER DEFAULT 0,
                level INTEGER DEFAULT 1,
                quests_completed INTEGER DEFAULT 0,
                kills INTEGER DEFAULT 0,
                cause_of_death TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE INDEX IF NOT EXISTS idx_characters_user ON characters(user_id);
            CREATE INDEX IF NOT EXISTS idx_sessions_user ON game_sessions(user_id);
            CREATE INDEX IF NOT EXISTS idx_sessions_character ON game_sessions(character_id);
            CREATE INDEX IF NOT EXISTS idx_narrative_session ON narrative_entries(session_id);
            CREATE INDEX IF NOT EXISTS idx_inventory_character ON inventory(character_id);
            CREATE INDEX IF NOT EXISTS idx_combat_session ON combat_log(session_id);
            CREATE INDEX IF NOT EXISTS idx_world_session ON world_state(session_id);
            CREATE INDEX IF NOT EXISTS idx_achievements_user ON achievements(user_id);
            CREATE INDEX IF NOT EXISTS idx_leaderboard_score ON leaderboard(score DESC);
        """)
        await db.commit()
