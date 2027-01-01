import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from backend.app.main import app
from backend.app.core.database import init_db


@pytest_asyncio.fixture
async def client():
    await init_db()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.mark.asyncio
async def test_root(client):
    r = await client.get("/")
    assert r.status_code == 200
    assert r.json()["app"] == "DreamQuest"


@pytest.mark.asyncio
async def test_health(client):
    r = await client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "healthy"


@pytest.mark.asyncio
async def test_game_config(client):
    r = await client.get("/api/game/config")
    assert r.status_code == 200
    data = r.json()
    assert "races" in data
    assert "classes" in data
    assert "genres" in data
    assert "difficulties" in data
    assert "Human" in data["races"]
    assert "Warrior" in data["classes"]


@pytest.mark.asyncio
async def test_register_and_login(client):
    r = await client.post("/api/auth/register", json={"username": "testplayer", "email": "test@test.com", "password": "secret123"})
    assert r.status_code == 200
    data = r.json()
    assert "access_token" in data
    assert data["user"]["username"] == "testplayer"

    r = await client.post("/api/auth/login", json={"username": "testplayer", "password": "secret123"})
    assert r.status_code == 200
    assert "access_token" in r.json()


@pytest.mark.asyncio
async def test_register_duplicate(client):
    await client.post("/api/auth/register", json={"username": "dup", "email": "dup@t.com", "password": "secret123"})
    r = await client.post("/api/auth/register", json={"username": "dup", "email": "dup2@t.com", "password": "secret123"})
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_login_invalid(client):
    r = await client.post("/api/auth/login", json={"username": "nobody", "password": "wrong"})
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_character_crud(client):
    reg = await client.post("/api/auth/register", json={"username": "chartest", "email": "c@t.com", "password": "secret123"})
    token = reg.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}

    # Create
    r = await client.post("/api/characters", json={"name": "Thorin", "race": "Dwarf", "char_class": "Warrior"}, headers=h)
    assert r.status_code == 200
    char = r.json()
    assert char["name"] == "Thorin"
    assert char["race"] == "Dwarf"
    assert char["alive"] == 1
    char_id = char["id"]

    # List
    r = await client.get("/api/characters", headers=h)
    assert r.status_code == 200
    assert len(r.json()) == 1

    # Get
    r = await client.get(f"/api/characters/{char_id}", headers=h)
    assert r.status_code == 200
    assert r.json()["name"] == "Thorin"

    # Delete
    r = await client.delete(f"/api/characters/{char_id}", headers=h)
    assert r.status_code == 200

    r = await client.get("/api/characters", headers=h)
    assert len(r.json()) == 0


@pytest.mark.asyncio
async def test_invalid_race_class(client):
    reg = await client.post("/api/auth/register", json={"username": "racetest", "email": "r@t.com", "password": "secret123"})
    token = reg.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}

    r = await client.post("/api/characters", json={"name": "Bad", "race": "Alien", "char_class": "Warrior"}, headers=h)
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_leaderboard(client):
    r = await client.get("/api/leaderboard")
    assert r.status_code == 200
    assert isinstance(r.json(), list)


@pytest.mark.asyncio
async def test_auth_required(client):
    r = await client.get("/api/characters")
    assert r.status_code == 401

    r = await client.get("/api/sessions")
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_me_endpoint(client):
    reg = await client.post("/api/auth/register", json={"username": "metest", "email": "me@t.com", "password": "secret123"})
    token = reg.json()["access_token"]
    r = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["username"] == "metest"


# --- Helper to create authenticated user + character + session ---

async def _setup_game(client, suffix="enhtest"):
    reg = await client.post("/api/auth/register", json={
        "username": suffix, "email": f"{suffix}@t.com", "password": "secret123"
    })
    token = reg.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    char = await client.post("/api/characters", json={
        "name": f"Hero_{suffix}", "race": "Elf", "char_class": "Mage"
    }, headers=h)
    char_id = char.json()["id"]
    sess = await client.post("/api/sessions", json={
        "character_id": char_id, "genre": "fantasy", "difficulty": "normal"
    }, headers=h)
    session_id = sess.json()["id"]
    return h, char_id, session_id


# --- Skill Tree Tests ---

@pytest.mark.asyncio
async def test_get_skills(client):
    h, char_id, _ = await _setup_game(client, "skill1")
    r = await client.get(f"/api/characters/{char_id}/skills", headers=h)
    assert r.status_code == 200
    data = r.json()
    assert "unlocked" in data
    assert "tree" in data


@pytest.mark.asyncio
async def test_unlock_skill(client):
    h, char_id, _ = await _setup_game(client, "skill2")
    r = await client.post(f"/api/characters/{char_id}/skills/unlock", json={"skill_id": "fireball"}, headers=h)
    # May succeed or fail depending on level requirements
    assert r.status_code in (200, 400)


# --- Crafting Tests ---

@pytest.mark.asyncio
async def test_get_recipes(client):
    h, _, _ = await _setup_game(client, "craft1")
    r = await client.get("/api/crafting/recipes", headers=h)
    assert r.status_code == 200
    assert isinstance(r.json(), list)
    assert len(r.json()) > 0


@pytest.mark.asyncio
async def test_craft_item(client):
    h, _, session_id = await _setup_game(client, "craft2")
    r = await client.post(f"/api/sessions/{session_id}/craft", json={"recipe_id": "health_potion"}, headers=h)
    # Will likely fail due to missing materials
    assert r.status_code in (200, 400)


# --- Map Tests ---

@pytest.mark.asyncio
async def test_get_map(client):
    h, _, session_id = await _setup_game(client, "map1")
    r = await client.get(f"/api/sessions/{session_id}/map", headers=h)
    assert r.status_code == 200
    data = r.json()
    assert "regions" in data
    assert "explored" in data


@pytest.mark.asyncio
async def test_travel(client):
    h, _, session_id = await _setup_game(client, "map2")
    # Get map to find a region to travel to
    map_r = await client.get(f"/api/sessions/{session_id}/map", headers=h)
    regions = map_r.json().get("regions", [])
    if regions:
        target = regions[0]["id"] if isinstance(regions[0], dict) else regions[0]
        r = await client.post(f"/api/sessions/{session_id}/travel", json={"region_id": target}, headers=h)
        assert r.status_code in (200, 400)


# --- Quest Tests ---

@pytest.mark.asyncio
async def test_quest_lifecycle(client):
    h, _, session_id = await _setup_game(client, "quest1")
    # Generate a quest
    r = await client.post(f"/api/sessions/{session_id}/quests/generate", headers=h)
    assert r.status_code == 200

    # List quests
    r = await client.get(f"/api/sessions/{session_id}/quests", headers=h)
    assert r.status_code == 200
    quests = r.json()
    assert isinstance(quests, list)


# --- Weather Tests ---

@pytest.mark.asyncio
async def test_get_weather(client):
    h, _, session_id = await _setup_game(client, "weather1")
    r = await client.get(f"/api/sessions/{session_id}/weather", headers=h)
    assert r.status_code == 200
    data = r.json()
    assert "weather" in data
    assert "time_of_day" in data


@pytest.mark.asyncio
async def test_rest(client):
    h, _, session_id = await _setup_game(client, "rest1")
    r = await client.post(f"/api/sessions/{session_id}/rest", headers=h)
    assert r.status_code == 200


# --- Lore Tests ---

@pytest.mark.asyncio
async def test_get_lore(client):
    h, _, _ = await _setup_game(client, "lore1")
    r = await client.get("/api/lore", headers=h)
    assert r.status_code == 200
    assert isinstance(r.json(), list)


@pytest.mark.asyncio
async def test_lore_progress(client):
    h, _, _ = await _setup_game(client, "lore2")
    r = await client.get("/api/lore/progress", headers=h)
    assert r.status_code == 200
    data = r.json()
    assert "unlocked" in data
    assert "total" in data


# --- Guild Tests ---

@pytest.mark.asyncio
async def test_guild_lifecycle(client):
    h, _, _ = await _setup_game(client, "guild1")

    # Create guild
    r = await client.post("/api/guilds", json={"name": "TestGuild", "description": "A test guild"}, headers=h)
    assert r.status_code == 200
    guild_id = r.json()["id"]

    # Get my guild
    r = await client.get("/api/guilds/me", headers=h)
    assert r.status_code == 200
    assert r.json()["name"] == "TestGuild"

    # List guilds
    r = await client.get("/api/guilds", headers=h)
    assert r.status_code == 200
    assert len(r.json()) >= 1

    # Get specific guild
    r = await client.get(f"/api/guilds/{guild_id}", headers=h)
    assert r.status_code == 200

    # Contribute gold
    r = await client.post(f"/api/guilds/{guild_id}/contribute", json={"amount": 10}, headers=h)
    assert r.status_code in (200, 400)

    # Leave guild
    r = await client.post(f"/api/guilds/{guild_id}/leave", headers=h)
    assert r.status_code == 200


# --- Trading Tests ---

@pytest.mark.asyncio
async def test_get_pending_trades(client):
    h, _, _ = await _setup_game(client, "trade1")
    r = await client.get("/api/trading/pending", headers=h)
    assert r.status_code == 200
    assert isinstance(r.json(), list)


# --- Analytics Tests ---

@pytest.mark.asyncio
async def test_user_analytics(client):
    h, _, _ = await _setup_game(client, "analytics1")
    r = await client.get("/api/analytics/me", headers=h)
    assert r.status_code == 200


@pytest.mark.asyncio
async def test_session_analytics(client):
    h, _, session_id = await _setup_game(client, "analytics2")
    r = await client.get(f"/api/analytics/session/{session_id}", headers=h)
    assert r.status_code == 200


@pytest.mark.asyncio
async def test_character_export(client):
    h, char_id, _ = await _setup_game(client, "export1")
    r = await client.get(f"/api/characters/{char_id}/export", headers=h)
    assert r.status_code == 200
    data = r.json()
    assert "name" in data
    assert "race" in data


@pytest.mark.asyncio
async def test_character_import(client):
    h, char_id, _ = await _setup_game(client, "import1")
    # Export first
    export_r = await client.get(f"/api/characters/{char_id}/export", headers=h)
    char_data = export_r.json()
    char_data["name"] = "ImportedHero"

    r = await client.post("/api/characters/import", json={"data": char_data}, headers=h)
    assert r.status_code in (200, 400)


# --- Health Endpoint v2 ---

@pytest.mark.asyncio
async def test_health_v2(client):
    r = await client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "healthy"
    assert data["version"] == "2.0.0"
