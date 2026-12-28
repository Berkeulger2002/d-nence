#!/usr/bin/env python3
"""Merge Orbit's reviewed legacy words and tier estimates into local Mongo.

Curated approvals take priority over reviewed Battle words. Draft CEFR labels
only inform the game tier of words already in Mongo; they are not saved as CEFR.
Dry run unless --apply is passed.
"""

import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.orbit_activate_zemberek_pool import DEFAULT_URI, local_uri
from scripts.orbit_import_words import normalize_word

ROOT = Path(__file__).resolve().parents[1]
WORDS = ROOT / "words"
CEFR_TIER = {"A1": 1, "A2": 1, "B1": 2, "B2": 2, "C1": 3}


def tsv(name):
    with (WORDS / name).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def legacy_sources():
    curated = {row["word"]: row for row in tsv("orbit-curated-v1.tsv")}
    review = json.loads((WORDS / "orbit-curated-v1-review.json").read_text(encoding="utf-8"))
    approved = set(review["approved"])
    if approved - curated.keys() or approved & set(review["pendingReview"]):
        raise ValueError("Eski kürasyon onay listesi tutarsız")
    conflicts = {row["word"] for row in tsv("orbit-a1-c1-conflicts.tsv")}
    chosen = {}
    for word in approved:
        chosen[word] = (int(curated[word]["tier"]), "orbit-curated-v1", None)
    for row in tsv("orbit-reviewed-v2.tsv"):
        word = row["word"]
        if word not in chosen:
            chosen[word] = (CEFR_TIER[row["cefrLevel"]], "orbit-reviewed-v2", row["pos"])
    drafts = {row["word"]: CEFR_TIER[row["cefrLevel"]]
              for row in tsv("orbit-a1-c1-draft.tsv") if row["word"] not in conflicts}
    if any(normalize_word(word) != word or tier not in (1, 2, 3)
           for word, (tier, _, _) in chosen.items()):
        raise ValueError("Eski kelime kaynağında geçersiz kelime veya zorluk var")
    return chosen, drafts


def plan(existing, chosen, drafts):
    operations = []
    preserved = Counter()
    for word, (tier, source, pos) in sorted(chosen.items()):
        old = existing.get(word)
        if old and (old.get("status") == "blocked" or old.get("cefrLevel")):
            preserved["editor_decision"] += 1
            continue
        if old and old.get("tier") == tier and old.get("status") == "ok":
            continue
        operations.append((word, tier, source, pos, old))
    for word, tier in sorted(drafts.items()):
        if word in chosen or word not in existing:
            continue
        old = existing[word]
        if old.get("status") != "ok" or old.get("cefrLevel"):
            preserved["editor_decision"] += 1
        elif old.get("tier") != tier:
            operations.append((word, tier, "draft-tier", None, old))
    return operations, preserved


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--mongo-uri", default=DEFAULT_URI)
    args = parser.parse_args(argv)
    chosen, drafts = legacy_sources()
    from pymongo import MongoClient, UpdateOne
    from bson import json_util
    with MongoClient(local_uri(args.mongo_uri), serverSelectionTimeoutMS=5000) as client:
        words = client.get_default_database()["words"]
        existing = {row["word"]: row for row in words.find({"langCode": "tr"})}
        operations, preserved = plan(existing, chosen, drafts)
        new = [item for item in operations if item[4] is None]
        changes = [item for item in operations if item[4] is not None]
        summary = {"apply": args.apply, "legacySources": len(chosen),
                   "new": len(new), "reclassified": len(changes),
                   "newTiers": dict(sorted(Counter(item[1] for item in new).items())),
                   "preserved": dict(preserved)}
        if not args.apply:
            print(json.dumps(summary, ensure_ascii=False))
            return
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup = Path("/private/tmp") / f"orbit-legacy-words-before-{stamp}.jsonl"
        with backup.open("w", encoding="utf-8") as handle:
            for *_, old in changes:
                handle.write(json_util.dumps(old, ensure_ascii=False) + "\n")
        now = datetime.now(timezone.utc)
        writes = []
        for word, tier, source, pos, old in operations:
            if old:
                fields = {"tier": tier, "updatedAt": now}
                if source != "draft-tier":
                    fields["status"] = "ok"
                writes.append(UpdateOne({"_id": old["_id"], "tier": old.get("tier"),
                                         "status": old["status"]},
                                        {"$set": fields}))
            else:
                writes.append(UpdateOne({"langCode": "tr", "word": word},
                                        {"$setOnInsert": {"word": word, "langCode": "tr",
                                         "length": len(word), "rank": None, "tier": tier,
                                         "cefrLevel": None, "pos": pos, "status": "ok",
                                         "blockReason": None, "source": source,
                                         "updatedAt": now}}, upsert=True))
        changed = inserted = 0
        for offset in range(0, len(writes), 500):
            result = words.bulk_write(writes[offset:offset + 500], ordered=False)
            changed += result.modified_count
            inserted += result.upserted_count
        summary.update({"updated": changed, "inserted": inserted, "backup": str(backup)})
        print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
