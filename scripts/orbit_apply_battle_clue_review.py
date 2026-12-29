#!/usr/bin/env python3
"""Apply editor-approved meaning clues to all published Battle levels.

Dry run by default. A reviewed CSV must have a chosen clue for every word.
The original level set is preserved. Active match snapshots are updated too.
"""

import argparse
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.orbit_activate_zemberek_pool import DEFAULT_URI, local_uri


def upper_tr(value):
    return value.replace("i", "İ").replace("ı", "I").upper()


def useful(clue, answer):
    clue = clue.strip()
    if not 8 <= len(clue) <= 180:
        return False
    if re.search(r"\d+\s*harfli|ilk harfi|son harfi|harfle başlar", clue, re.I):
        return False
    return re.search(r"(?<![A-ZÇĞİÖŞÜ])" + re.escape(answer)
                     + r"(?![A-ZÇĞİÖŞÜ])", upper_tr(clue)) is None


def reviewed_clues(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    result = {}
    pending = []
    for row in rows:
        word = upper_tr(row["Kelime"].strip())
        clue = row["Seçilen ipucu (inceleyip yazın)"].strip()
        state = row["İnceleme durumu"].strip()
        if not word or word in result:
            raise ValueError(f"Boş veya yinelenen kelime: {word!r}")
        if state not in {"approved", "existing_semantic"} or not useful(clue, word):
            pending.append(word)
        else:
            result[word] = clue
    if pending:
        raise ValueError(f"Önce {len(pending)} kelimenin anlam ipucunu onayla. "
                         f"İlk örnekler: {', '.join(pending[:12])}")
    return result


def words_of(level):
    solution = level["solution"]
    return ["".join(solution[i] for i in word["cells"])
            for word in level["words"]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("review_csv", type=Path)
    parser.add_argument("--mongo-uri", default=DEFAULT_URI)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    approved = reviewed_clues(args.review_csv)
    from bson import json_util
    from pymongo import MongoClient
    with MongoClient(local_uri(args.mongo_uri), serverSelectionTimeoutMS=5000) as client:
        db = client.get_default_database()
        levels = list(db["battle-levels"].find())
        matches = list(db["battle-matches"].find({"status": {"$in": ["ACTIVE", "WAITING"]}}))
        missing = sorted({word for doc in levels for word in words_of(doc["level"])
                          if word not in approved})
        if missing:
            raise ValueError(f"{len(missing)} yayınlanmış kelimenin onaylı ipucu yok: "
                             + ", ".join(missing[:12]))
        level_changes = [(doc, [approved[word] for word in words_of(doc["level"])])
                         for doc in levels]
        level_changes = [(doc, clues) for doc, clues in level_changes
                         if doc.get("clues") != clues]
        match_changes = []
        skipped_matches = 0
        for doc in matches:
            names = words_of(doc["level"])
            if any(word not in approved for word in names):
                skipped_matches += 1
                continue
            clues = [approved[word] for word in names]
            if doc.get("clues") != clues:
                match_changes.append((doc, clues))
        summary = {"publishedLevels": len(levels), "reviewedWords": len(approved),
                   "levelsToUpdate": len(level_changes), "openMatchesToUpdate": len(match_changes),
                   "oldOpenMatchesSkipped": skipped_matches, "apply": args.apply}
        if not args.apply:
            print(json.dumps(summary, ensure_ascii=False))
            return
        backup = Path("/tmp") / ("donence-battle-clues-before-" +
                  datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + ".jsonl")
        with backup.open("w", encoding="utf-8") as handle:
            for collection, changes in (("battle-levels", level_changes),
                                        ("battle-matches", match_changes)):
                for doc, _ in changes:
                    handle.write(json_util.dumps({"collection": collection, "document": doc},
                                                 ensure_ascii=False) + "\n")
        for doc, clues in level_changes:
            db["battle-levels"].update_one({"_id": doc["_id"], "clues": doc.get("clues")},
                                           {"$set": {"clues": clues}})
        for doc, clues in match_changes:
            update = {"clues": clues}
            used = list(doc.get("owlWordIds") or [-1, -1])
            old_clues = doc.get("clues") or []
            names = words_of(doc["level"])
            for seat, word_id in enumerate(used):
                if 0 <= word_id < len(names) and word_id < len(old_clues) \
                        and not useful(old_clues[word_id], names[word_id]):
                    used[seat] = -1
            if used != (doc.get("owlWordIds") or [-1, -1]):
                update["owlWordIds"] = used
            db["battle-matches"].update_one({"_id": doc["_id"], "clues": doc.get("clues")},
                                            {"$set": update})
        print(json.dumps({**summary, "backup": str(backup)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
