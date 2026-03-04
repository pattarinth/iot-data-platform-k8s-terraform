from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from pymongo import MongoClient
import os

app = FastAPI(title="IoT Ingestion API", version="1.0.0")

MONGO_USER = os.getenv("MONGO_USER", "admin")
MONGO_PASS = os.getenv("MONGO_PASS", "admin123")
MONGO_HOST = os.getenv("MONGO_HOST", "mongodb")
MONGO_PORT = int(os.getenv("MONGO_PORT", "27017"))
MONGO_DB = os.getenv("MONGO_DB", "iot")
MONGO_COLLECTION = os.getenv("MONGO_COLLECTION", "telemetry")

def get_collection():
    uri = f"mongodb://{MONGO_USER}:{MONGO_PASS}@{MONGO_HOST}:{MONGO_PORT}/admin"
    client = MongoClient(uri, serverSelectionTimeoutMS=3000)
    # trigger connection early
    client.admin.command("ping")
    return client[MONGO_DB][MONGO_COLLECTION]

class Telemetry(BaseModel):
    device_id: str = Field(..., examples=["device-001"])
    temperature_c: float = Field(..., examples=[22.5])
    humidity_pct: float = Field(..., examples=[45.0])
    ts: datetime | None = None  # optional; server will set if missing

@app.get("/healthz")
def healthz():
    return {"status": "ok"}

@app.post("/ingest")
def ingest(payload: Telemetry):
    try:
        col = get_collection()
        doc = payload.model_dump()
        if doc.get("ts") is None:
            doc["ts"] = datetime.now(timezone.utc)
        result = col.insert_one(doc)
        return {"inserted_id": str(result.inserted_id)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Mongo error: {e}")
