import os
from fastapi import FastAPI
import psycopg2
from pymongo import MongoClient

app = FastAPI(title="FastAPI Backend Service")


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


@app.get("/")
def health_check():
    return {
        "status": "ok",
        "service": "fastapi_service",
        "message": "FastAPI backend is running",
        "databases": {
            "postgres": {
                "host": os.getenv("POSTGRES_HOST", "postgres_db"),
                "port": int(os.getenv("POSTGRES_PORT", "5432")),
                "database": os.getenv("POSTGRES_DB", "app_db"),
                "user": os.getenv("POSTGRES_USER", "postgres"),
                "connection": check_postgres(),
            },
            "mongodb": {
                "host": os.getenv("MONGO_HOST", "mongo_db"),
                "port": int(os.getenv("MONGO_PORT", "27017")),
                "user": os.getenv("MONGO_INITDB_ROOT_USERNAME", "root"),
                "auth_source": "admin",
                "connection": check_mongo(),
            },
        },
    }
