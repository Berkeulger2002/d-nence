#!/usr/bin/env python3
"""Remove the exact words in a local review report from local MongoDB.

Dry run by default. --apply saves full documents to a timestamped JSONL backup.
"""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.orbit_activate_zemberek_pool import DEFAULT_URI, local_uri

DEFAULT_REPORT = Path(__file__).resolve().parents[1] / "words/orbit_removed_report.json"


def report_words(path):
    report = json.loads(path.read_text(encoding="utf-8"))
    groups = report["removed_by_reason"]
    if not isinstance(groups, dict) or not groups:
        raise ValueError("Çıkarma raporunda gerekçe grupları bulunamadı")
    words = []
    for entries in groups.values():
        for entry in entries:
            word = entry if isinstance(entry, str) else entry["removed"]
            if not isinstance(word, str) or not word:
                raise ValueError("Çıkarma raporunda geçersiz kelime")
            words.append(word)
    if len(words) != report["removed_total"] or len(set(words)) != len(words):
        raise ValueError("Çıkarma raporundaki sayı veya benzersizlik tutarsız")
    return sorted(words)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--mongo-uri", default=DEFAULT_URI)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args(argv)
    from bson import json_util
    from pymongo import MongoClient

    names = report_words(args.report)
    with MongoClient(local_uri(args.mongo_uri), serverSelectionTimeoutMS=5000) as client:
        db = client.get_default_database()
        docs = list(db.words.find({"langCode": "tr", "word": {"$in": names}}))
        found = {doc["word"] for doc in docs}
        summary = {"apply": args.apply, "reportWords": len(names),
                   "matched": len(docs), "alreadyMissing": len(set(names) - found)}
        published = db.levels.find({"status": "APPROVED"},
                                   {"date": 1, "wordTexts": 1, "usedWords": 1})
        in_use = [level.get("date") for level in published
                  if found.intersection(level.get("wordTexts") or [])
                  or found.intersection(level.get("usedWords") or [])]
        if in_use:
            raise ValueError(f"Yayımlanmış günlük seviyelerde kelime bulunuyor: {in_use}")
        if not args.apply:
            print(json.dumps(summary, ensure_ascii=False))
            return
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup = Path("/private/tmp") / f"orbit-removed-words-before-{stamp}.jsonl"
        with backup.open("w", encoding="utf-8") as handle:
            for doc in docs:
                handle.write(json_util.dumps(doc, ensure_ascii=False) + "\n")
        ids = [doc["_id"] for doc in docs]
        result = db.words.delete_many({"_id": {"$in": ids}}) if ids else None
        summary.update({"deleted": result.deleted_count if result else 0,
                        "backup": str(backup)})
        print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
