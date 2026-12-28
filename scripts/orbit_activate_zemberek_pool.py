#!/usr/bin/env python3
"""Activate the pinned local Zemberek pool for the existing level generators.

Only this project's local orbit_bundle MongoDB is writable. Existing blocked
and manually approved records are left alone. Dry run unless --apply is set.
"""

import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "words/orbit-zemberek-2-7-candidates.tsv"
REPORT = ROOT / "words/orbit-zemberek-2-7-report.json"
SOURCE_ID = "zemberek-gdd-2-7-v3"
DEFAULT_URI = "mongodb://127.0.0.1:27020/orbit_bundle?replicaSet=rsOrbitBundle&directConnection=true"


def pool_rows():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest() != report["outputSha256"]:
        raise ValueError("Zemberek aday dosyası sabitlenen kaynakla eşleşmiyor")
    with SOURCE.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    if len(rows) != report["candidateCount"] or len({row["word"] for row in rows}) != len(rows):
        raise ValueError("Zemberek aday sayısı veya benzersizliği değişmiş")
    if any(row["source"] != SOURCE_ID or row["reviewStatus"] != "pending"
           or not 2 <= len(row["word"]) <= 7 for row in rows):
        raise ValueError("Zemberek aday dosyası beklenen biçimde değil")
    return rows


def difficulty(row):
    """Frequency rank is a game heuristic, never a CEFR assessment."""
    rank = int(row["rank"]) if row["rank"] else None
    tier = 1 if rank and rank <= 5000 else 2 if rank and rank <= 15000 else 3
    if row["tier"] and int(row["tier"]) != tier:
        raise ValueError(f"Dosyadaki zorluk uyuşmuyor: {row['word']}")
    return tier


def plan(rows, existing):
    changes = []
    skipped = Counter()
    by_tier = Counter()
    for row in rows:
        old = existing.get(row["word"])
        if old and (old.get("source") != SOURCE_ID or old.get("status") != "pending"
                    or old.get("cefrLevel") or old.get("blockReason")):
            skipped[old.get("status") or "other"] += 1
            continue
        tier = difficulty(row)
        by_tier[tier] += 1
        changes.append((row, old, tier))
    return changes, skipped, by_tier


def local_uri(uri):
    parsed = urlparse(uri)
    if (parsed.scheme != "mongodb" or parsed.hostname not in ("localhost", "127.0.0.1")
            or parsed.port != 27020 or parsed.path != "/orbit_bundle"
            or parsed.username or parsed.password):
        raise ValueError("Yalnız yerel 127.0.0.1:27020/orbit_bundle veritabanı güncellenebilir")
    return uri


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--mongo-uri", default=os.environ.get("ORBIT_MONGODB_URI", DEFAULT_URI))
    args = parser.parse_args(argv)
    uri = local_uri(args.mongo_uri)
    rows = pool_rows()

    from pymongo import InsertOne, MongoClient, UpdateOne
    with MongoClient(uri, serverSelectionTimeoutMS=5000) as client:
        words = client.get_default_database()["words"]
        existing = {doc["word"]: doc for doc in words.find(
            {"langCode": "tr", "word": {"$in": [row["word"] for row in rows]}})}
        changes, skipped, tiers = plan(rows, existing)
        summary = {"source": SOURCE_ID, "candidates": len(rows), "toActivate": len(changes),
                   "byTier": dict(sorted(tiers.items())), "preserved": dict(skipped),
                   "apply": args.apply}
        if not args.apply:
            print(json.dumps(summary, ensure_ascii=False))
            return

        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup = Path("/private/tmp") / f"orbit-zemberek-before-{stamp}.jsonl"
        with backup.open("w", encoding="utf-8") as handle:
            for _, old, _ in changes:
                if old:
                    handle.write(json.dumps(old, ensure_ascii=False, default=str) + "\n")

        operations = []
        now = datetime.now(timezone.utc)
        for row, old, tier in changes:
            if old:
                operations.append(UpdateOne(
                    {"_id": old["_id"], "status": "pending", "source": SOURCE_ID},
                    {"$set": {"tier": tier, "status": "ok", "updatedAt": now}}))
            else:
                operations.append(InsertOne({
                    "word": row["word"], "langCode": "tr", "length": len(row["word"]),
                    "rank": int(row["rank"]) if row["rank"] else None,
                    "tier": tier, "cefrLevel": None, "pos": row["pos"],
                    "source": SOURCE_ID, "status": "ok", "blockReason": None,
                    "updatedAt": now}))
        updated = inserted = 0
        for offset in range(0, len(operations), 500):
            result = words.bulk_write(operations[offset:offset + 500], ordered=False)
            updated += result.modified_count
            inserted += result.inserted_count
        summary.update({"updated": updated, "inserted": inserted, "backup": str(backup)})
        print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
