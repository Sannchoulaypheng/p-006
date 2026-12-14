import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import psycopg2
from pymongo import MongoClient

app = FastAPI(title="FastAPI Backend Service")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def check_postgres() -> str:
    try:
        conn = psycopg2.connect(
            host=os.getenv("POSTGRES_HOST", "postgres_db"),
            port=int(os.getenv("POSTGRES_PORT", "5432")),
            dbname=os.getenv("POSTGRES_DB", "app_db"),
            user=os.getenv("POSTGRES_USER", "postgres"),
            password=os.getenv("POSTGRES_PASSWORD", ""),
            connect_timeout=2,
        )
        conn.close()
        return "connected"
    except Exception as exc:
        return f"error: {exc.__class__.__name__}"


def check_mongo() -> str:
    try:
        user = os.getenv("MONGO_INITDB_ROOT_USERNAME", "root")
        password = os.getenv("MONGO_INITDB_ROOT_PASSWORD", "")
        host = os.getenv("MONGO_HOST", "mongo_db")
        port = int(os.getenv("MONGO_PORT", "27017"))
        uri = f"mongodb://{user}:{password}@{host}:{port}/?authSource=admin"
        client = MongoClient(uri, serverSelectionTimeoutMS=2000)
        client.admin.command("ping")
        client.close()
        return "connected"
    except Exception as exc:
        return f"error: {exc.__class__.__name__}"


def build_health_response() -> dict:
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
                "host": os.getenv("POSTGRES_HOST", "postgres_db"),
                "port": int(os.getenv("POSTGRES_PORT", "5432")),
                "database": os.getenv("POSTGRES_DB", "app_db"),
                "user": os.getenv("POSTGRES_USER", "postgres"),
                "connection": pg_status,
            },
            "mongodb": {
                "host": os.getenv("MONGO_HOST", "mongo_db"),
                "port": int(os.getenv("MONGO_PORT", "27017")),
                "user": os.getenv("MONGO_INITDB_ROOT_USERNAME", "root"),
                "auth_source": "admin",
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
