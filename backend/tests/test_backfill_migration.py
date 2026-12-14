import sys
from pathlib import Path

import mongomock
from bson import ObjectId

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import backfill_user_id as migration  # noqa: E402


def _db():
    return mongomock.MongoClient().get_database("voxdocs_test")


def test_backfill_is_idempotent_and_uses_session_owner():
    db = _db()
    owner = str(ObjectId())
    other = str(ObjectId())
    db.users.insert_many(
        [
            {"_id": ObjectId(owner), "email": "owner@example.com"},
            {"_id": ObjectId(other), "email": "other@example.com"},
        ]
    )

    owned_session = db.sessions.insert_one({"_id": ObjectId(), "user_id": owner}).inserted_id
    other_session = db.sessions.insert_one({"_id": ObjectId(), "user_id": other}).inserted_id
    orphan_session = db.sessions.insert_one({"_id": ObjectId()}).inserted_id

    db.messages.insert_many(
        [
            {"_id": ObjectId(), "session_id": str(owned_session)},
            {"_id": ObjectId(), "session_id": str(other_session)},
            {"_id": ObjectId(), "session_id": str(orphan_session)},
            {"_id": ObjectId(), "session_id": str(ObjectId())},
        ]
    )
    db.documents.insert_one({"_id": ObjectId(), "filename": "legacy.pdf"})

    assert migration.orphan_counts(db) == {
        "sessions": 1,
        "messages": 4,
        "documents": 1,
    }

    result = migration.backfill(db, owner)
    assert result == {
        "sessions": 1,
        "messages_from_sessions": 3,
        "messages_from_owner": 1,
        "documents": 1,
    }
    assert migration.orphan_counts(db) == {"sessions": 0, "messages": 0, "documents": 0}

    by_session = {
        str(message["session_id"]): message["user_id"]
        for message in db.messages.find({}, {"session_id": 1, "user_id": 1})
    }
    assert by_session[str(other_session)] == other
    assert by_session[str(owned_session)] == owner
    assert by_session[str(orphan_session)] == owner

    assert migration.backfill(db, owner) == {
        "sessions": 0,
        "messages_from_sessions": 0,
        "messages_from_owner": 0,
        "documents": 0,
    }
