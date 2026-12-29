#!/usr/bin/env python3
"""Publish generated Battle levels from the full word pool to local Mongo.

Dry run by default. Only levels with reviewed semantic clues for all seven
words may be imported. Levels are selected by unique shape and limited word
reuse. Existing levels are backed up before --apply.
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
from generator.battle import BattleConfig, check_battle_candidate
from generator.difficulty import TARGETS

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = "full-pool-v1"


def clue_for(word, available):
    clue = available.get(word)
    if not isinstance(clue, str) or not 8 <= len(clue.strip()) <= 180:
        return None
    if "harfli" in clue.lower() or "ilk harfi" in clue.lower():
        return None
    return clue.strip()


def payload(raw):
    return {"schemaVersion": 1, "puzzleId": max(1, int(raw["levelHash"][:7], 16)),
            "revision": 1, "date": datetime.now(timezone.utc).date().isoformat(),
            "langCode": "tr", "templateId": "battle-freeform",
            "cols": raw["cols"], "rows": raw["rows"], "cells": raw["cells"],
            "words": raw["words"], "start": raw["start"],
            "solution": raw["solution"], "par": raw["par"],
            "budget": raw["par"] + 5}


def words_of(level):
    return ["".join(level["solution"][cell] for cell in word["cells"])
            for word in level["words"]]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, action="append", required=True)
    parser.add_argument("--target", type=int, default=100)
    parser.add_argument("--source-id", default=DEFAULT_SOURCE)
    parser.add_argument("--mongo-uri", default=DEFAULT_URI)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args(argv)
    if not 1 <= args.target <= 1000:
        raise ValueError("Hedef 1–1000 arasında olmalı")
    paths = sorted({path for directory in args.input for path in directory.glob("*.json")})
    raw_levels = [json.loads(path.read_text(encoding="utf-8")) for path in paths]
    raw_levels.sort(key=lambda raw: (-raw.get("quality", 0), raw["puzzleHash"]))
    clues = json.loads((ROOT / "words/battle-clues.json").read_text(encoding="utf-8"))
    from bson import json_util
    from pymongo import MongoClient
    with MongoClient(local_uri(args.mongo_uri), serverSelectionTimeoutMS=5000) as client:
        db = client.get_default_database()
        collection = db["battle-levels"]
        existing = list(collection.find({}, {"_id": 1, "shapeHash": 1, "migrationSource": 1}))
        old_hashes = {doc["_id"] for doc in existing}
        old_shapes = {doc["shapeHash"] for doc in existing}
        old_batch = {doc["_id"] for doc in existing if doc.get("migrationSource") == args.source_id}
        wanted_words = {word for raw in raw_levels for word in words_of(raw)}
        words = {doc["word"]: doc for doc in db.words.find(
            {"langCode": "tr", "word": {"$in": list(wanted_words)}},
            {"word": 1, "tier": 1, "status": 1, "pos": 1, "_id": 0})}
        selected = []
        used_shapes = set()
        used_words = Counter()
        word_sets = []
        for raw in raw_levels:
            if len(selected) >= args.target:
                break
            if raw["puzzleHash"] in old_hashes and raw["puzzleHash"] not in old_batch:
                continue
            if raw["shapeHash"] in used_shapes:
                continue
            if raw["shapeHash"] in old_shapes and raw["puzzleHash"] not in old_batch:
                continue
            check_battle_candidate(raw, BattleConfig(min_word_length=3,
                    max_two_letter_words=0, exact_6x6=True))
            names = words_of(raw)
            if any(word not in words or words[word]["status"] != "ok" for word in names):
                continue
            if any(clue_for(word, clues) is None for word in names):
                continue
            if Counter(words[word]["tier"] for word in names) != Counter(TARGETS[7]):
                continue
            name_set = set(names)
            if any(len(name_set & previous) > 1 for previous in word_sets):
                continue
            if any(used_words[word] >= 3 for word in names):
                continue
            selected.append(raw)
            used_shapes.add(raw["shapeHash"])
            word_sets.append(name_set)
            used_words.update(names)
        to_insert = [raw for raw in selected if raw["puzzleHash"] not in old_hashes]
        summary = {"candidates": len(raw_levels), "target": args.target,
                   "selected": len(selected), "toInsert": len(to_insert),
                   "alreadyImported": len(selected) - len(to_insert),
                   "genericClues": 0, "apply": args.apply}
        if len(selected) < args.target:
            raise RuntimeError(f"Yalnız {len(selected)} uygun ve farklı aday bulundu")
        if not args.apply:
            print(json.dumps(summary, ensure_ascii=False))
            return
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup = Path("/private/tmp") / f"orbit-battle-generated-before-{stamp}.jsonl"
        with backup.open("w", encoding="utf-8") as handle:
            for doc in collection.find():
                handle.write(json_util.dumps(doc, ensure_ascii=False) + "\n")
        now = datetime.now(timezone.utc)
        for raw in to_insert:
            names = words_of(raw)
            collection.insert_one({"_id": raw["puzzleHash"],
                "shapeHash": raw["shapeHash"], "fingerprint": raw["puzzleHash"],
                "level": payload(raw), "clues": [clue_for(word, clues) for word in names],
                "publishedAt": now, "migrationSource": args.source_id,
                "generation": raw.get("generation"), "quality": raw.get("quality")})
        print(json.dumps({**summary, "inserted": len(to_insert),
                          "backup": str(backup)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
