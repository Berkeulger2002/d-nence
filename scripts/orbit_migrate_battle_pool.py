#!/usr/bin/env python3
"""Move historical Battle JSON levels into the local MongoDB pool.

Levels using removed/blocked words or a stale tier mix go to the archive
collection, not matchmaking. Dry run unless --apply is passed.
"""

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.orbit_activate_zemberek_pool import DEFAULT_URI, local_uri
from generator.difficulty import TARGETS

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = ROOT / "backend/src/test/resources/battle/pool"


def words_of(level):
    return ["".join(level["solution"][cell] for cell in word["cells"])
            for word in level["words"]]


def classify(entry, words):
    level = entry["level"]
    names = words_of(level)
    invalid = [word for word in names if word not in words
               or words[word].get("status") != "ok"]
    if invalid:
        return "removed_or_blocked_word"
    if Counter(words[word].get("tier") for word in names) != Counter(TARGETS[7]):
        return "old_difficulty_mix"
    if (level["cols"] != 6 or level["rows"] != 6 or
            len(level["words"]) != 7 or not 18 <= len(level["cells"]) <= 25 or
            not 6 <= level["par"] <= 14 or
            len(entry.get("clues", [])) != 7):
        return "invalid_battle_shape_or_clues"
    return None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--mongo-uri", default=DEFAULT_URI)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args(argv)
    files = sorted(args.source.glob("*.json"))
    if not files:
        raise ValueError("Eski Battle JSON havuzu bulunamadı")
    entries = [json.loads(path.read_text(encoding="utf-8")) for path in files]
    if len({entry["puzzleHash"] for entry in entries}) != len(entries):
        raise ValueError("Eski Battle havuzunda tekrar eden bulmaca var")
    from bson import json_util
    from pymongo import MongoClient
    with MongoClient(local_uri(args.mongo_uri), serverSelectionTimeoutMS=5000) as client:
        db = client.get_default_database()
        names = {word for entry in entries for word in words_of(entry["level"])}
        words = {item["word"]: item for item in db.words.find(
            {"langCode": "tr", "word": {"$in": list(names)}},
            {"word": 1, "tier": 1, "status": 1, "_id": 0})}
        decisions = [(entry, classify(entry, words)) for entry in entries]
        summary = {"sourceLevels": len(entries),
                   "playable": sum(reason is None for _, reason in decisions),
                   "archived": dict(Counter(reason for _, reason in decisions if reason)),
                   "apply": args.apply}
        if not args.apply:
            print(json.dumps(summary, ensure_ascii=False))
            return
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup = Path("/private/tmp") / f"orbit-battle-levels-before-{stamp}.jsonl"
        with backup.open("w", encoding="utf-8") as handle:
            for name in ("battle-levels", "battle-levels-archive"):
                for doc in db[name].find():
                    handle.write(json_util.dumps({"collection": name, "document": doc},
                                                ensure_ascii=False) + "\n")
        counts = Counter()
        now = datetime.now(timezone.utc)
        for entry, reason in decisions:
            if reason is None:
                doc = {"_id": entry["puzzleHash"], "shapeHash": entry["shapeHash"],
                       "fingerprint": entry["puzzleHash"], "level": entry["level"],
                       "clues": entry["clues"], "publishedAt": now,
                       "migrationSource": "legacy-json"}
                result = db["battle-levels"].update_one(
                    {"_id": doc["_id"]}, {"$setOnInsert": doc}, upsert=True)
                counts["insertedPlayable"] += bool(result.upserted_id)
            else:
                doc = {"_id": entry["puzzleHash"], "shapeHash": entry["shapeHash"],
                       "level": entry["level"], "clues": entry["clues"],
                       "reason": reason, "archivedAt": now}
                result = db["battle-levels-archive"].update_one(
                    {"_id": doc["_id"]}, {"$setOnInsert": doc}, upsert=True)
                counts["insertedArchive"] += bool(result.upserted_id)
        print(json.dumps({**summary, **counts, "backup": str(backup)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
