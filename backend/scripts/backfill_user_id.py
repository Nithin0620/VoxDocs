#!/usr/bin/env python3
"""Backfill ``user_id`` ownership onto legacy sessions, messages, and documents.

P2 made every tenant-scoped collection owned by a user. Rows written before
that change have a missing/null ``user_id``. This script assigns those orphan
rows to a designated owner and is safe to run multiple times (it only touches
rows whose ``user_id`` is still null/missing).

Usage (from ``backend/``):

    python scripts/backfill_user_id.py --owner-email you@example.com --dry-run
    python scripts/backfill_user_id.py --owner-email you@example.com
    python scripts/backfill_user_id.py --owner-id <mongo_object_id>

Messages are first attributed from their session's owner, then any still-orphan
messages fall back to the designated owner. Existing non-null owners are never
overwritten.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bson import ObjectId  # noqa: E402
from pymongo import ASCENDING, DESCENDING, MongoClient  # noqa: E402

from app import config  # noqa: E402


def _connect():
    client = MongoClient(config.MONGODB_URI, serverSelectionTimeoutMS=10_000)
    client.admin.command("ping")
    return client, client[config.DATABASE_NAME]


def _resolve_owner(db, owner_id=None, owner_email=None):
    if owner_id:
        try:
            obj_id = ObjectId(owner_id)
        except Exception as exc:
            raise SystemExit(f"Invalid --owner-id: {owner_id}") from exc
        user = db.users.find_one({"_id": obj_id})
    elif owner_email:
        user = db.users.find_one({"email": owner_email})
    else:
        user = None

    if not user:
        raise SystemExit("Owner not found. Pass a valid --owner-id or --owner-email.")
    return str(user["_id"])


def _count(collection, query):
    return collection.count_documents(query)


def _ensure_indexes(db):
    db.sessions.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    db.sessions.create_index([("user_id", ASCENDING), ("updated_at", DESCENDING)])
    db.messages.create_index(
        [("user_id", ASCENDING), ("session_id", ASCENDING), ("created_at", ASCENDING)]
    )
    db.documents.create_index([("user_id", ASCENDING), ("uploaded_at", DESCENDING)])
    db.documents.create_index([("user_id", ASCENDING), ("filename", ASCENDING)])


def orphan_counts(db) -> dict:
    """Return how many rows in each collection still lack an owner."""
    return {
        "sessions": _count(db.sessions, {"user_id": None}),
        "messages": _count(db.messages, {"user_id": None}),
        "documents": _count(db.documents, {"user_id": None}),
    }


def backfill(db, owner_id: str) -> dict:
    """Assign orphan rows to ``owner_id``. Safe to run repeatedly."""
    _ensure_indexes(db)

    sessions_result = db.sessions.update_many(
        {"user_id": None}, {"$set": {"user_id": owner_id}}
    )

    messages_from_sessions = 0
    for session in db.sessions.find({"user_id": {"$ne": None}}, {"user_id": 1}):
        result = db.messages.update_many(
            {"session_id": str(session["_id"]), "user_id": None},
            {"$set": {"user_id": session["user_id"]}},
        )
        messages_from_sessions += result.modified_count

    messages_result = db.messages.update_many(
        {"user_id": None}, {"$set": {"user_id": owner_id}}
    )
    documents_result = db.documents.update_many(
        {"user_id": None}, {"$set": {"user_id": owner_id}}
    )

    return {
        "sessions": sessions_result.modified_count,
        "messages_from_sessions": messages_from_sessions,
        "messages_from_owner": messages_result.modified_count,
        "documents": documents_result.modified_count,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner-id", help="Mongo ObjectId of the user to own legacy rows")
    parser.add_argument("--owner-email", help="Email of the user to own legacy rows")
    parser.add_argument("--dry-run", action="store_true", help="Report only; write nothing")
    args = parser.parse_args()

    client, db = _connect()
    try:
        owner_id = _resolve_owner(db, args.owner_id, args.owner_email)
        print(f"Owner: {owner_id}")
        print("Orphan rows:", orphan_counts(db))

        if args.dry_run:
            print("Dry run: no changes written.")
            return 0

        print("Backfilled:", backfill(db, owner_id))
        print("Remaining orphans:", orphan_counts(db))
        return 0
    finally:
        client.close()


if __name__ == "__main__":
    raise SystemExit(main())
