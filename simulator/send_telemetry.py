import argparse
import json
import random
import time
from datetime import datetime, timezone

import urllib.request

def post_json(url: str, payload: dict, timeout: int = 5):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8")

def make_payload(device_id: str):
    # realistic-ish ranges
    temp = round(random.uniform(-2, 35), 1)
    humidity = round(random.uniform(20, 90), 1)
    return {
        "device_id": device_id,
        "temperature_c": temp,
        "humidity_pct": humidity,
        "ts": datetime.now(timezone.utc).isoformat()
    }

def main():
    parser = argparse.ArgumentParser(description="IoT telemetry simulator")
    parser.add_argument("--url", default="http://localhost:8000/ingest", help="Ingest endpoint URL")
    parser.add_argument("--devices", type=int, default=5, help="Number of devices to simulate")
    parser.add_argument("--interval", type=float, default=1.0, help="Seconds between rounds")
    parser.add_argument("--rounds", type=int, default=20, help="How many rounds to send (use 0 for infinite)")
    args = parser.parse_args()

    device_ids = [f"device-{i:03d}" for i in range(1, args.devices + 1)]
    sent = 0
    round_no = 0

    print(f"[simulator] url={args.url} devices={args.devices} interval={args.interval}s rounds={args.rounds}")

    while True:
        round_no += 1
        for d in device_ids:
            payload = make_payload(d)
            try:
                resp = post_json(args.url, payload)
                sent += 1
                print(f"[simulator] sent #{sent} {d} temp={payload['temperature_c']} hum={payload['humidity_pct']} -> {resp}")
            except Exception as e:
                print(f"[simulator] ERROR sending {d}: {e}")

        if args.rounds != 0 and round_no >= args.rounds:
            break
        time.sleep(args.interval)

    print(f"[simulator] done. total_sent={sent}")

if __name__ == "__main__":
    main()
