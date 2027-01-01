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

            -- Enhancement tables --

            CREATE TABLE IF NOT EXISTS character_skills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                character_id INTEGER NOT NULL,
                skill_key TEXT NOT NULL,
                skill_name TEXT NOT NULL,
                tier INTEGER DEFAULT 1,
                unlocked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (character_id) REFERENCES characters(id),
                UNIQUE(character_id, skill_key)
            );

            CREATE TABLE IF NOT EXISTS parties (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                leader_user_id INTEGER NOT NULL,
                leader_character_id INTEGER NOT NULL,
                session_id INTEGER NOT NULL,
                max_size INTEGER DEFAULT 4,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (leader_user_id) REFERENCES users(id),
                FOREIGN KEY (session_id) REFERENCES game_sessions(id)
            );

            CREATE TABLE IF NOT EXISTS party_members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                party_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                character_id INTEGER NOT NULL,
                role TEXT DEFAULT 'member',
                is_active INTEGER DEFAULT 1,
                joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (party_id) REFERENCES parties(id),
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (character_id) REFERENCES characters(id)
            );

            CREATE TABLE IF NOT EXISTS side_quests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                quest_key TEXT NOT NULL,
                name TEXT NOT NULL,
                description TEXT DEFAULT '',
                quest_data TEXT DEFAULT '{}',
                status TEXT DEFAULT 'active',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES game_sessions(id)
            );

            CREATE TABLE IF NOT EXISTS lore_codex (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                session_id INTEGER,
                lore_key TEXT NOT NULL,
                category TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                unlocked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id),
                UNIQUE(user_id, lore_key)
            );

            CREATE TABLE IF NOT EXISTS guilds (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                description TEXT DEFAULT '',
                emblem TEXT DEFAULT 'shield',
                leader_user_id INTEGER NOT NULL,
                gold_bank INTEGER DEFAULT 0,
                level INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (leader_user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS guild_members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                role TEXT DEFAULT 'member',
                contribution_xp INTEGER DEFAULT 0,
                contribution_gold INTEGER DEFAULT 0,
                joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (guild_id) REFERENCES guilds(id),
                FOREIGN KEY (user_id) REFERENCES users(id),
                UNIQUE(guild_id, user_id)
            );

            CREATE TABLE IF NOT EXISTS trade_offers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                from_user_id INTEGER NOT NULL,
                from_character_id INTEGER NOT NULL,
                to_user_id INTEGER NOT NULL,
                to_character_id INTEGER NOT NULL,
                offered_items TEXT DEFAULT '[]',
                offered_gold INTEGER DEFAULT 0,
                requested_items TEXT DEFAULT '[]',
                requested_gold INTEGER DEFAULT 0,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (from_user_id) REFERENCES users(id),
                FOREIGN KEY (to_user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS analytics_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                event_type TEXT NOT NULL,
                event_data TEXT DEFAULT '{}',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES game_sessions(id),
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS npc_relationships (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                character_id INTEGER NOT NULL,
                npc_name TEXT NOT NULL,
                reputation INTEGER DEFAULT 0,
                interactions INTEGER DEFAULT 0,
                last_interaction TEXT DEFAULT '',
                FOREIGN KEY (session_id) REFERENCES game_sessions(id),
                FOREIGN KEY (character_id) REFERENCES characters(id),
                UNIQUE(session_id, character_id, npc_name)
            );

            CREATE INDEX IF NOT EXISTS idx_skills_character ON character_skills(character_id);
            CREATE INDEX IF NOT EXISTS idx_party_session ON parties(session_id);
            CREATE INDEX IF NOT EXISTS idx_party_members ON party_members(party_id);
            CREATE INDEX IF NOT EXISTS idx_side_quests_session ON side_quests(session_id);
            CREATE INDEX IF NOT EXISTS idx_lore_user ON lore_codex(user_id);
            CREATE INDEX IF NOT EXISTS idx_guild_members ON guild_members(guild_id);
            CREATE INDEX IF NOT EXISTS idx_trade_users ON trade_offers(from_user_id, to_user_id);
            CREATE INDEX IF NOT EXISTS idx_analytics_session ON analytics_events(session_id);
            CREATE INDEX IF NOT EXISTS idx_analytics_user ON analytics_events(user_id);
            CREATE INDEX IF NOT EXISTS idx_npc_rel ON npc_relationships(session_id, character_id);
        """)
        await db.commit()
