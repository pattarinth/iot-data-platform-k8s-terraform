import os
import time
from datetime import datetime, timezone
from pymongo import MongoClient, DESCENDING

MONGO_USER = os.getenv("MONGO_USER", "admin")
MONGO_PASS = os.getenv("MONGO_PASS", "admin123")
MONGO_HOST = os.getenv("MONGO_HOST", "mongodb")
MONGO_PORT = int(os.getenv("MONGO_PORT", "27017"))

RAW_DB = os.getenv("MONGO_DB", "iot")
RAW_COLLECTION = os.getenv("RAW_COLLECTION", "telemetry")
OUT_COLLECTION = os.getenv("OUT_COLLECTION", "telemetry_processed")

POLL_SECONDS = int(os.getenv("POLL_SECONDS", "5"))

def mongo():
    uri = f"mongodb://{MONGO_USER}:{MONGO_PASS}@{MONGO_HOST}:{MONGO_PORT}/admin"
    client = MongoClient(uri, serverSelectionTimeoutMS=3000)
    client.admin.command("ping")
    return client

def classify(temp_c: float, humidity_pct: float) -> str:
    if temp_c >= 30:
        return "HOT"
    if temp_c <= 5:
        return "COLD"
    if humidity_pct >= 70:
        return "HUMID"
    return "NORMAL"

def main():
    client = mongo()
    db = client[RAW_DB]
    raw = db[RAW_COLLECTION]
    out = db[OUT_COLLECTION]

    print(f"[processor] connected to mongodb://{MONGO_HOST}:{MONGO_PORT} db={RAW_DB}")

    last_seen_ts = None
    while True:
        query = {}
        if last_seen_ts is not None:
            query = {"ts": {"$gt": last_seen_ts}}

        docs = list(raw.find(query).sort("ts", DESCENDING).limit(50))

        if docs:
            for d in reversed(docs):
                ts = d.get("ts") or datetime.now(timezone.utc)
                status = classify(float(d.get("temperature_c", 0)), float(d.get("humidity_pct", 0)))
                out.insert_one({
                    "device_id": d.get("device_id"),
                    "temperature_c": d.get("temperature_c"),
                    "humidity_pct": d.get("humidity_pct"),
                    "ts": ts,
                    "status": status,
                    "processed_at": datetime.now(timezone.utc),
                })
                last_seen_ts = ts
                print(f"[processor] processed device={d.get('device_id')} status={status} ts={ts}")
        else:
            print("[processor] no new telemetry")

        time.sleep(POLL_SECONDS)

if __name__ == "__main__":
    main()
