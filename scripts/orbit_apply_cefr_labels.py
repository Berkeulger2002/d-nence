#!/usr/bin/env python3
"""Apply editor-confirmed CEFR labels from the complete local review JSON.

Unlabeled rows remain unchanged. C2_DROP rows become blocked. Dry run by default.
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

ROOT = Path(__file__).resolve().parents[1]
LEVEL_TIER = {"A1": 1, "A2": 1, "B1": 2, "B2": 2, "C1": 3}
POS = {"isim", "fiil", "sıfat", "zarf", "edat", "bağlaç", "zamir", "ünlem"}


def validated_rows(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = data["words"]
    names = [row["word"] for row in rows]
    if len(names) != len(set(names)) or len(rows) != data["meta"]["total"]:
        raise ValueError("İnceleme dosyasında satır sayısı veya benzersizlik tutarsız")
    for row in rows:
        level = row.get("cefrLevel")
        if row.get("pos") not in POS:
            raise ValueError(f"Sözcük türü geçersiz: {row['word']}")
        if level is not None and level not in (*LEVEL_TIER, "C2_DROP"):
            raise ValueError(f"CEFR etiketi geçersiz: {row['word']}")
        if level and (row.get("status") not in ({"blocked"} if level == "C2_DROP" else
                                                  {"ok", "blocked"})):
            raise ValueError(f"CEFR ve durum uyuşmuyor: {row['word']}")
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path,
                        default=ROOT / "words/orbit_cefr_review.json")
    parser.add_argument("--mongo-uri", default=DEFAULT_URI)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args(argv)
    from bson import json_util
    from pymongo import MongoClient, UpdateOne

    rows = validated_rows(args.input)
    with MongoClient(local_uri(args.mongo_uri), serverSelectionTimeoutMS=5000) as client:
        words = client.get_default_database().words
        docs = {row["word"]: row for row in words.find({"langCode": "tr"})}
        if set(docs) != {row["word"] for row in rows}:
            raise ValueError("MongoDB ve inceleme dosyası kelimeleri birebir eşleşmiyor")
        changed = []
        for row in rows:
            level = row["cefrLevel"]
            if level is None:
                continue
            old = docs[row["word"]]
            fields = ({"cefrLevel": level, "tier": LEVEL_TIER[level],
                       "status": row["status"],
                       "blockReason": (row.get("blockReason") or old.get("blockReason")
                                       or "Editör tarafından engellendi")
                       if row["status"] == "blocked" else None} if level != "C2_DROP" else
                      {"cefrLevel": "C2_DROP", "tier": None, "status": "blocked",
                       "blockReason": row.get("blockReason") or "C2_DROP: oyun için uygun değil"})
            fields["pos"] = row["pos"]
            if row.get("classificationBasis"):
                fields["classificationBasis"] = row["classificationBasis"]
                fields["classificationConfidence"] = row["classificationConfidence"]
            if any(old.get(key) != value for key, value in fields.items()):
                changed.append((old, fields))
        summary = {"apply": args.apply, "rows": len(rows),
                   "labeled": sum(bool(row["cefrLevel"]) for row in rows),
                   "labelDistribution": dict(Counter(row["cefrLevel"] for row in rows
                                                    if row["cefrLevel"])),
                   "toUpdate": len(changed)}
        if not args.apply:
            print(json.dumps(summary, ensure_ascii=False))
            return
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup = Path("/private/tmp") / f"orbit-cefr-before-{stamp}.jsonl"
        with backup.open("w", encoding="utf-8") as handle:
            for old, _ in changed:
                handle.write(json_util.dumps(old, ensure_ascii=False) + "\n")
        now = datetime.now(timezone.utc)
        updates = [UpdateOne({"_id": old["_id"], "status": old.get("status"),
                              "tier": old.get("tier")},
                             {"$set": {**fields, "updatedAt": now}})
                   for old, fields in changed]
        count = 0
        for offset in range(0, len(updates), 500):
            count += words.bulk_write(updates[offset:offset + 500], ordered=False).modified_count
        summary.update({"updated": count, "backup": str(backup)})
        print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
