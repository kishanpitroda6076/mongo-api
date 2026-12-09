import json
import os
import random
import time
import urllib.error
import urllib.request

API_URL = os.environ.get(
    "API_URL",
    "https://YOUR-PROJECT.vercel.app/api/data"
)
INGEST_TOKEN = os.environ.get("INGEST_TOKEN")


def send_reading():
    reading = {
        "voltage": round(random.uniform(210, 240), 2),
        "current": round(random.uniform(1, 10), 2),
        "temperature": round(random.uniform(20, 45), 2),
        "power": round(random.uniform(100, 2000), 2),
    }

    headers = {"Content-Type": "application/json"}
    if INGEST_TOKEN:
        headers["X-Token"] = INGEST_TOKEN

    request = urllib.request.Request(
        API_URL,
        data=json.dumps(reading).encode("utf-8"),
        headers=headers,
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            print("Sent:", reading, "| HTTP:", response.status)
    except urllib.error.HTTPError as error:
        print("HTTP error:", error.code, error.read().decode("utf-8"))
    except Exception as error:
        print("Request failed:", error)


if __name__ == "__main__":
    print("Sending test readings to:", API_URL)
    try:
        while True:
            send_reading()
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nSender stopped.")
