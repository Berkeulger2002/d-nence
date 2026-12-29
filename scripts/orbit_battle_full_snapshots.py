#!/usr/bin/env python3
"""Split all approved 3-6 letter Orbit words into balanced Battle batches."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.orbit_activate_zemberek_pool import DEFAULT_URI, local_uri


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batches", type=int, default=5)
    parser.add_argument("--output", type=Path, default=Path("generated-battle-snapshots"))
    parser.add_argument("--mongo-uri", default=DEFAULT_URI)
    args = parser.parse_args(argv)
    if not 1 <= args.batches <= 100:
        raise ValueError("Parti sayısı 1–100 arasında olmalı")
    from pymongo import MongoClient
    with MongoClient(local_uri(args.mongo_uri), serverSelectionTimeoutMS=5000) as client:
        docs = list(client.get_default_database().words.find(
            {"langCode": "tr", "status": "ok", "length": {"$gte": 3, "$lte": 6}},
            {"word": 1, "tier": 1, "cefrLevel": 1, "status": 1, "_id": 0}))
    groups = defaultdict(list)
    for doc in docs:
        groups[(doc["tier"], len(doc["word"]))].append(doc)
    batches = [[] for _ in range(args.batches)]
    for key, values in sorted(groups.items()):
        for index, doc in enumerate(sorted(values, key=lambda item: item["word"])):
            batches[index % args.batches].append(doc)
    args.output.mkdir(parents=True, exist_ok=True)
    for index, batch in enumerate(batches):
        path = args.output / f"batch-{index + 1:02d}.json"
        path.write_text(json.dumps({"words": batch, "strictCefr": True},
                                   ensure_ascii=False), encoding="utf-8")
        print(json.dumps({"file": str(path), "words": len(batch),
                          "tiers": dict(Counter(doc["tier"] for doc in batch))},
                         ensure_ascii=False))


if __name__ == "__main__":
    main()
