# DreamQuest — AI Dungeon Master

An AI-powered interactive RPG where a large language model serves as your Dungeon Master, generating dynamic narratives, managing combat encounters, and tracking your adventure through procedurally generated worlds.

## Features

- **AI Dungeon Master** — LLM-driven storytelling with branching narratives across 8 genres (fantasy, sci-fi, horror, steampunk, post-apocalyptic, mythological, pirate, western)
- **Character Creation** — 8 races (Human, Elf, Dwarf, Orc, Halfling, Gnome, Dragonborn, Tiefling) × 8 classes (Warrior, Mage, Rogue, Cleric, Ranger, Paladin, Necromancer, Bard) with D&D-style stat rolling (4d6 drop lowest)
- **Turn-Based Combat** — D20-based system with attack, defend, cast spells, flee, and use items; critical hits, fumbles, and enemy counterattacks
- **Inventory System** — Collect weapons, armor, potions, scrolls, and quest items with rarity tiers; equip gear and use consumables mid-combat
- **World State Tracking** — Persistent locations, NPCs, and quest progress across sessions
- **Permadeath & Leaderboard** — Characters can die permanently; compete on the Hall of Legends leaderboard
- **Streaming Narratives** — Real-time SSE-based text streaming with typing animation
- **Multi-Provider LLM Support** — OpenAI, Anthropic, and Google AI backends
- **4 Difficulty Modes** — Easy, Normal, Hard, Nightmare with distinct DM personalities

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

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/register` | Create account |
| POST | `/api/auth/login` | Login |
| GET | `/api/game/config` | Races, classes, genres |
| POST | `/api/characters` | Create character |
| GET | `/api/characters` | List characters |
| POST | `/api/sessions` | Start adventure |
| POST | `/api/sessions/{id}/action` | Take action |
| POST | `/api/sessions/{id}/stream` | Stream action (SSE) |
| POST | `/api/sessions/{id}/combat` | Combat action |
| GET | `/api/sessions/{id}/inventory` | View inventory |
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
│   │   ├── api/routes.py          # All API endpoints
│   │   ├── core/
│   │   │   ├── auth.py            # JWT authentication
│   │   │   ├── cache.py           # Redis caching
│   │   │   ├── config.py          # Settings
│   │   │   └── database.py        # SQLite schema
│   │   ├── models/schemas.py      # Pydantic models
│   │   ├── services/
│   │   │   ├── combat.py          # Combat engine
│   │   │   ├── game_engine.py     # Core game logic
│   │   │   ├── narrative.py       # AI storytelling
│   │   │   ├── providers.py       # LLM providers
│   │   │   └── world.py          # World state
│   │   ├── utils/
│   │   │   ├── dice.py            # D20 dice system
│   │   │   └── logger.py          # Logging
│   │   └── main.py                # FastAPI entry
│   └── tests/
├── frontend/
│   └── src/
│       ├── components/            # UI components
│       ├── pages/                 # Route pages
│       ├── api.js                 # API client
│       ├── store.js               # Zustand state
│       └── App.jsx                # Router
├── docker-compose.yml
├── Dockerfile
└── README.md
```

## License

MIT
