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
