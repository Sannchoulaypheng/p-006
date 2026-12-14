from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import psycopg2
from pymongo import MongoClient

from db import (
    create_collection,
    create_table,
    create_user,
    delete_user,
    get_mongo_config,
    get_postgres_config,
    read_user,
    update_user,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        await create_table()
    except Exception:
        # Allow service to boot cleanly even if DB is still starting
        pass
    yield


app = FastAPI(title="FastAPI Backend Service", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class UserPayload(BaseModel):
    username: str = Field(..., min_length=1, max_length=50)
    password: str = Field(..., min_length=1, max_length=50)


def check_postgres() -> str:
    cfg = get_postgres_config()
    try:
        conn = psycopg2.connect(
            host=cfg["host"],
            port=cfg["port"],
            dbname=cfg["database"],
            user=cfg["user"],
            password=cfg["password"],
            connect_timeout=2,
        )
        conn.close()
        return "connected"
    except Exception as exc:
        return f"error: {exc.__class__.__name__}"


def check_mongo() -> str:
    cfg = get_mongo_config()
    try:
        uri = (
            f"mongodb://{cfg['username']}:{cfg['password']}"
            f"@{cfg['host']}:{cfg['port']}/?authSource={cfg['auth_source']}"
        )
        client = MongoClient(uri, serverSelectionTimeoutMS=2000)
        client.admin.command("ping")
        client.close()
        return "connected"
    except Exception as exc:
        return f"error: {exc.__class__.__name__}"


def build_health_response() -> dict:
    pg_cfg = get_postgres_config()
    mongo_cfg = get_mongo_config()
    pg_status = check_postgres()
    mongo_status = check_mongo()
    all_healthy = pg_status == "connected" and mongo_status == "connected"

    return {
        "status": "ok" if all_healthy else "degraded",
        "service": "fastapi_service",
        "network": "app-network",
        "message": "FastAPI backend is running",
        "databases": {
            "postgres": {
                "host": pg_cfg["host"],
                "port": pg_cfg["port"],
                "database": pg_cfg["database"],
                "user": pg_cfg["user"],
                "connection": pg_status,
            },
            "mongodb": {
                "host": mongo_cfg["host"],
                "port": mongo_cfg["port"],
                "database": mongo_cfg["database"],
                "user": mongo_cfg["username"],
                "auth_source": mongo_cfg["auth_source"],
                "connection": mongo_status,
            },
        },
    }


@app.get("/")
def root_status():
    return build_health_response()


@app.get("/health")
def health_check():
    return build_health_response()


@app.post("/")
def read_root(name: str, age: int):
    return {
        "status": "ok",
        "name": name,
        "age": age,
        "message": f"Hello {name}, age {age}",
    }


@app.api_route("/init-db", methods=["GET", "POST"])
async def init_db():
    try:
        await create_table()
        existing_users = await read_user()
        seeded = False
        if not existing_users:
            await create_user("laypheng", "123456")
            seeded = True
        users = await read_user()
        collections = create_collection("users")
        return {
            "status": "ok",
            "message": "Databases initialized successfully",
            "postgres": {
                "table": "users",
                "seeded_default_user": seeded,
                "user_count": len(users),
                "users": users,
            },
            "mongodb": {
                "collections": collections,
            },
        }
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database initialization failed: {exc}",
        ) from exc


@app.post("/users", status_code=status.HTTP_201_CREATED)
async def api_create_user(payload: UserPayload):
    try:
        await create_table()
        created = await create_user(payload.username.strip(), payload.password)
        return {"status": "ok", "user": created}
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create user: {exc}",
        ) from exc


@app.get("/users")
async def api_read_users():
    try:
        await create_table()
        users = await read_user()
        return {"status": "ok", "count": len(users), "users": users}
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to read users: {exc}",
        ) from exc


@app.put("/users/{id}")
async def api_update_user(id: int, payload: UserPayload):
    try:
        updated = await update_user(id, payload.username.strip(), payload.password)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update user: {exc}",
        ) from exc

    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id={id} not found",
        )
    return {"status": "ok", "user": updated}


@app.delete("/users/{id}")
async def api_delete_user(id: int):
    try:
        deleted = await delete_user(id)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete user: {exc}",
        ) from exc

    if deleted is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id={id} not found",
        )
    return {"status": "ok", "deleted": deleted}
