from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from passlib.context import CryptContext
from jose import JWTError, jwt
from app.core.config import settings
from app.core.database import get_db

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_access_token(user_id: int, username: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(hours=settings.jwt_expiry_hours)
    payload = {"sub": str(user_id), "username": username, "exp": expire}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


async def get_current_user(creds: Optional[HTTPAuthorizationCredentials] = Depends(security)):
    if not creds:
        return None
    try:
        payload = jwt.decode(creds.credentials, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        user_id = int(payload.get("sub"))
        async with get_db() as db:
            cursor = await db.execute("SELECT id, username, email, created_at FROM users WHERE id = ?", (user_id,))
            user = await cursor.fetchone()
            return dict(user) if user else None
    except (JWTError, ValueError):
        return None


async def require_user(creds: HTTPAuthorizationCredentials = Depends(HTTPBearer())):
    user = await get_current_user(creds)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return user


async def register_user(username: str, email: str, password: str) -> dict:
    async with get_db() as db:
        cursor = await db.execute("SELECT id FROM users WHERE username = ? OR email = ?", (username, email))
        if await cursor.fetchone():
            raise HTTPException(status_code=400, detail="Username or email already exists")
        hashed = hash_password(password)
        cursor = await db.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
            (username, email, hashed)
        )
        await db.commit()
        user_id = cursor.lastrowid
        return {"id": user_id, "username": username, "email": email}


async def authenticate_user(username: str, password: str) -> dict:
    async with get_db() as db:
        cursor = await db.execute("SELECT * FROM users WHERE username = ?", (username,))
        user = await cursor.fetchone()
        if not user or not verify_password(password, user["password_hash"]):
            raise HTTPException(status_code=401, detail="Invalid credentials")
        return {"id": user["id"], "username": user["username"], "email": user["email"]}
