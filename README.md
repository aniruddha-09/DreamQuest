# DreamQuest — AI Dungeon Master

An AI-powered interactive RPG where a large language model serves as your Dungeon Master, generating dynamic narratives, managing combat encounters, and tracking your adventure through procedurally generated worlds.

## Features

### Core RPG
- **AI Dungeon Master** — LLM-driven storytelling with branching narratives across 8 genres (fantasy, sci-fi, horror, steampunk, post-apocalyptic, mythological, pirate, western)
- **Character Creation** — 8 races × 8 classes with D&D-style stat rolling (4d6 drop lowest)
- **Turn-Based Combat** — D20-based system with attack, defend, cast spells, flee, and use items; critical hits and fumbles
- **Inventory System** — Weapons, armor, potions, scrolls, and quest items with rarity tiers
- **Permadeath & Leaderboard** — Characters can die permanently; compete on the Hall of Legends

### Enhancement Systems
- **Skill Trees** — 8 class-specific trees with 3 tiers (Apprentice → Journeyman → Master); active, passive, and ultimate abilities with level requirements and MP costs
- **Crafting System** — 12 recipes for potions, weapons, armor, and accessories; material-based with quality rolls
- **Status Effects** — 13 effects (poison, burn, stun, freeze, charm, sleep, etc.) with environmental hazards
- **Boss Encounters** — Multi-phase bosses with unique abilities, loot tables, and level-scaled difficulty
- **World Map** — Fog of war exploration, region connections, random encounters, and boss locations
- **Side Quests** — Procedurally generated quests (fetch, kill, escort, explore) with progress tracking and rewards
- **Weather & Day-Night Cycle** — 10 weather types, 5 time periods, combat/exploration modifiers, blood moon and magical aurora events
- **Lore Codex** — 11 collectible entries across 4 categories (races, world, history, magic) with unlock progress

### Social & Multiplayer
- **Guild System** — Create and join guilds with gold banks, contribution tracking, and member management
- **Player Trading** — Item and gold trading between players with offer/accept/decline workflows
- **Party System** — 2-4 player parties with leader roles
- **NPC Reputation** — Track relationships with NPCs across sessions

### Analytics & Meta
- **Player Analytics** — Session tracking, win/loss stats, auto-difficulty scaling
- **Character Export/Import** — JSON-based character portability
- **Streaming Narratives** — Real-time SSE-based text streaming with typing animation
- **Multi-Provider LLM** — OpenAI, Anthropic, and Google AI backends

## Tech Stack

**Backend:** Python, FastAPI, SQLite (aiosqlite), Redis, JWT auth, SSE streaming  
**Frontend:** React 18, Vite, TailwindCSS, Zustand, Framer Motion  
**AI:** OpenAI / Anthropic / Google provider abstraction with structured response parsing

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 20+
- Redis (optional — graceful fallback)
- API key for at least one LLM provider

### Setup

```bash
# Clone
git clone https://github.com/aniruddha-09/DreamQuest.git
cd DreamQuest

# Backend
cp .env.example .env
# Edit .env with your API keys
pip install -r backend/requirements.txt

# Frontend
cd frontend
npm install
cd ..
```

### Run

```bash
# Terminal 1 — Backend
uvicorn backend.app.main:app --reload

# Terminal 2 — Frontend
cd frontend
npm run dev
```

Open `http://localhost:5173`

### Docker

```bash
cp .env.example .env
# Edit .env with your API keys
docker compose up --build
```

Open `http://localhost:8000`

## API Endpoints

### Auth & Config
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/register` | Create account |
| POST | `/api/auth/login` | Login |
| GET | `/api/auth/me` | Current user |
| GET | `/api/game/config` | Races, classes, genres |

### Characters & Sessions
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/characters` | Create character |
| GET | `/api/characters` | List characters |
| POST | `/api/sessions` | Start adventure |
| POST | `/api/sessions/{id}/action` | Take action |
| POST | `/api/sessions/{id}/stream` | Stream action (SSE) |
| POST | `/api/sessions/{id}/combat` | Combat action |
| GET | `/api/sessions/{id}/inventory` | View inventory |

### Skills & Crafting
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/characters/{id}/skills` | View skill tree |
| POST | `/api/characters/{id}/skills/unlock` | Unlock skill |
| GET | `/api/crafting/recipes` | List recipes |
| POST | `/api/sessions/{id}/craft` | Craft item |

### World & Exploration
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/sessions/{id}/map` | View world map |
| POST | `/api/sessions/{id}/travel` | Travel to region |
| GET | `/api/sessions/{id}/weather` | Current weather |
| POST | `/api/sessions/{id}/rest` | Rest (advance 8h) |
| GET | `/api/sessions/{id}/quests` | Active quests |
| POST | `/api/sessions/{id}/quests/generate` | Generate quest |

### Social
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/guilds` | Create guild |
| GET | `/api/guilds` | List guilds |
| POST | `/api/guilds/{id}/join` | Join guild |
| POST | `/api/trading/offer` | Create trade |
| GET | `/api/trading/pending` | Pending trades |

### Analytics
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/analytics/me` | User stats |
| GET | `/api/characters/{id}/export` | Export character |
| POST | `/api/characters/import` | Import character |
| GET | `/api/leaderboard` | Hall of Legends |

## Testing

```bash
python -m pytest backend/tests/ -v
```

## Project Structure

```
DreamQuest/
├── backend/
│   ├── app/
│   │   ├── api/routes.py              # All API endpoints (60+)
│   │   ├── core/
│   │   │   ├── auth.py                # JWT authentication
│   │   │   ├── cache.py               # Redis caching
│   │   │   ├── config.py              # Settings
│   │   │   └── database.py            # SQLite schema (19 tables)
│   │   ├── models/schemas.py          # Pydantic models
│   │   ├── services/
│   │   │   ├── analytics.py           # Player analytics & export
│   │   │   ├── boss.py                # Boss encounters
│   │   │   ├── combat.py              # Combat engine
│   │   │   ├── crafting.py            # Crafting system
│   │   │   ├── game_engine.py         # Core game logic
│   │   │   ├── guild.py               # Guild management
│   │   │   ├── lore.py                # Lore codex
│   │   │   ├── map.py                 # World map & travel
│   │   │   ├── narrative.py           # AI storytelling
│   │   │   ├── party.py               # Party system
│   │   │   ├── providers.py           # LLM providers
│   │   │   ├── quests.py              # Side quest system
│   │   │   ├── skills.py              # Skill trees
│   │   │   ├── status_effects.py      # Status effects
│   │   │   ├── trading.py             # Player trading
│   │   │   ├── weather.py             # Weather & day-night
│   │   │   └── world.py               # World state
│   │   ├── utils/
│   │   │   ├── dice.py                # D20 dice system
│   │   │   └── logger.py              # Logging
│   │   └── main.py                    # FastAPI entry
│   └── tests/
├── frontend/
│   └── src/
│       ├── components/
│       │   ├── BossPanel.jsx          # Boss encounter UI
│       │   ├── CraftingPanel.jsx      # Crafting workshop
│       │   ├── LoreCodexPanel.jsx     # Lore codex browser
│       │   ├── QuestLogPanel.jsx      # Quest log
│       │   ├── SkillTreePanel.jsx     # Skill tree viewer
│       │   ├── WeatherPanel.jsx       # Weather & time display
│       │   ├── WorldMapPanel.jsx      # Fog of war map
│       │   └── ...                    # Core components
│       ├── pages/
│       │   ├── AnalyticsPage.jsx      # Player stats
│       │   ├── GuildPage.jsx          # Guild management
│       │   ├── TradingPage.jsx        # Trading post
│       │   └── ...                    # Core pages
│       ├── api.js                     # API client
│       ├── store.js                   # Zustand state
│       └── App.jsx                    # Router
├── docker-compose.yml
├── Dockerfile
└── README.md
```

## License

MIT
