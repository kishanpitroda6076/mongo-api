import os
import secrets
from datetime import datetime, timezone

from flask import Flask, jsonify, request
from pymongo import DESCENDING, MongoClient
from pymongo.errors import PyMongoError

app = Flask(__name__)


class PathFix:
    """Vercel can pass a rewritten path. Map /health, /data, /latest (with or without /api and index.py) to /api/..."""

    def __init__(self, wsgi):
        self.wsgi = wsgi

    def __call__(self, environ, start_response):
        path = environ.get("PATH_INFO", "").rstrip("/")
        for name in ("health", "data", "latest"):
            if path.endswith("/" + name):
                environ["PATH_INFO"] = "/api/" + name
                break
        return self.wsgi(environ, start_response)


app.wsgi_app = PathFix(app.wsgi_app)

# Vercel may reuse this module between invocations, so keep the client global.
_mongo_client = None
_readings = None


def get_collection():
    global _mongo_client, _readings

    if _readings is not None:
        return _readings

    uri = os.environ.get("MONGODB_URI")
    if not uri:
        raise RuntimeError("MONGODB_URI is not configured")

    _mongo_client = MongoClient(
        uri,
        serverSelectionTimeoutMS=5000,
        connectTimeoutMS=5000,
        maxPoolSize=10,
    )

    database = _mongo_client.get_default_database(default="live_dashboard")
    _readings = database["readings"]
    _readings.create_index([("received_at", DESCENDING)])
    return _readings


@app.get("/api/health")
def health():
    return jsonify({"status": "ok"})


@app.post("/api/data")
def receive_data():
    expected_token = os.environ.get("INGEST_TOKEN")
    if expected_token:
        supplied_token = request.headers.get("X-Token", "")
        if not secrets.compare_digest(supplied_token, expected_token):
            return jsonify({"error": "Unauthorized"}), 401

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Request body must be a JSON object"}), 400

    # Do not allow a sender to spoof the server timestamp.
    payload.pop("received_at", None)
    payload["received_at"] = datetime.now(timezone.utc)

    try:
        result = get_collection().insert_one(payload)
        return jsonify({
            "status": "success",
            "id": str(result.inserted_id),
            "received_at": payload["received_at"].isoformat(),
        }), 201
    except (PyMongoError, RuntimeError):
        app.logger.exception("Could not save reading")
        return jsonify({"error": "Could not save data"}), 503


@app.get("/api/latest")
def latest_data():
    try:
        limit = int(request.args.get("limit", "100"))
        if limit < 1:
            return jsonify({"error": "limit must be at least 1"}), 400
        limit = min(limit, 500)
    except ValueError:
        return jsonify({"error": "limit must be an integer"}), 400

    try:
        docs = list(
            get_collection()
            .find()
            .sort([("received_at", DESCENDING), ("_id", DESCENDING)])
            .limit(limit)
        )

        readings = []
        for doc in docs:
            doc["_id"] = str(doc["_id"])
            received_at = doc.get("received_at")
            if isinstance(received_at, datetime):
                if received_at.tzinfo is None:
                    received_at = received_at.replace(tzinfo=timezone.utc)
                doc["received_at"] = received_at.astimezone(
                    timezone.utc
                ).isoformat().replace("+00:00", "Z")
            readings.append(doc)

        return jsonify({
            "status": "success",
            "count": len(readings),
            "readings": readings,
        })
    except (PyMongoError, RuntimeError):
        app.logger.exception("Could not retrieve readings")
        return jsonify({"error": "Could not retrieve readings"}), 503
