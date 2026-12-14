import asyncio
import os
from pathlib import Path
from typing import Any, Optional

import asyncpg
from pymongo import MongoClient


def _load_env_file() -> None:
    """Load root .env when running locally (e.g. directly from VS Code)."""
    env_path = Path(__file__).resolve().parent.parent / ".env"
    try:
        from dotenv import load_dotenv

        load_dotenv(dotenv_path=env_path, override=False)
        return
    except ImportError:
        pass

    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_env_file()


def get_postgres_config() -> dict[str, Any]:
    return {
        "host": os.getenv("POSTGRES_HOST", "localhost"),
        "port": int(os.getenv("POSTGRES_PORT", "5432")),
        "user": os.getenv("POSTGRES_USER", "app_user"),
        "password": os.getenv("POSTGRES_PASSWORD", ""),
        "database": os.getenv("POSTGRES_DB", "app_db"),
    }


def get_mongo_config() -> dict[str, Any]:
    return {
        "host": os.getenv("MONGO_HOST", "localhost"),
        "port": int(os.getenv("MONGO_PORT", "27017")),
        "username": os.getenv("MONGO_INITDB_ROOT_USERNAME", "mongo_admin"),
        "password": os.getenv("MONGO_INITDB_ROOT_PASSWORD", ""),
        "database": os.getenv("MONGO_DB", os.getenv("POSTGRES_DB", "app_db")),
        "auth_source": os.getenv("MONGO_AUTH_SOURCE", "admin"),
    }


async def _get_pg_connection() -> asyncpg.Connection:
    cfg = get_postgres_config()
    return await asyncpg.connect(
        host=cfg["host"],
        port=cfg["port"],
        user=cfg["user"],
        password=cfg["password"],
        database=cfg["database"],
        timeout=5,
    )


async def create_table() -> dict[str, str]:
    conn = await _get_pg_connection()
    try:
        await conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                username VARCHAR(50) NOT NULL,
                password VARCHAR(50) NOT NULL
            )
            """
        )
        return {"status": "ok", "table": "users"}
    finally:
        await conn.close()


async def create_user(username: str, password: str) -> dict[str, Any]:
    conn = await _get_pg_connection()
    try:
        row = await conn.fetchrow(
            """
            INSERT INTO users (username, password)
            VALUES ($1, $2)
            RETURNING id, username, password
            """,
            username,
            password,
        )
        return dict(row)
    finally:
        await conn.close()


async def read_user() -> list[dict[str, Any]]:
    conn = await _get_pg_connection()
    try:
        rows = await conn.fetch("SELECT * FROM users ORDER BY id ASC")
        return [dict(row) for row in rows]
    finally:
        await conn.close()


async def update_user(id: int, username: str, password: str) -> Optional[dict[str, Any]]:
    conn = await _get_pg_connection()
    try:
        row = await conn.fetchrow(
            """
            UPDATE users
            SET username = $1, password = $2
            WHERE id = $3
            RETURNING id, username, password
            """,
            username,
            password,
            id,
        )
        return dict(row) if row else None
    finally:
        await conn.close()


async def delete_user(id: int) -> Optional[dict[str, Any]]:
    conn = await _get_pg_connection()
    try:
        row = await conn.fetchrow(
            """
            DELETE FROM users
            WHERE id = $1
            RETURNING id, username
            """,
            id,
        )
        if not row:
            return None
        return {"deleted": True, "id": row["id"], "username": row["username"]}
    finally:
        await conn.close()


def create_collection(name: str = "users") -> list[str]:
    cfg = get_mongo_config()
    uri = (
        f"mongodb://{cfg['username']}:{cfg['password']}"
        f"@{cfg['host']}:{cfg['port']}/?authSource={cfg['auth_source']}"
    )
    client = MongoClient(uri, serverSelectionTimeoutMS=3000)
    try:
        db = client[cfg["database"]]
        if name not in db.list_collection_names():
            db.create_collection(name)
        return db.list_collection_names()
    finally:
        client.close()


async def _run_local_test() -> None:
    await create_table()
    existing = await read_user()
    if not existing:
        await create_user("laypheng", "123456")
    users = await read_user()
    print("Users:", users)
    collections = create_collection("users")
    print("MongoDB collections:", collections)
    print("success")


if __name__ == "__main__":
    asyncio.run(_run_local_test())
