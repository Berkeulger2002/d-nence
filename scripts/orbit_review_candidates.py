#!/usr/bin/env python3
"""Review every Zemberek candidate against Orbit's existing local evidence.

Only words already used in the packaged Battle pool, with a valid prepared
clue and an unconflicted A1-C1 draft label, enter the selected import source.
All other candidates stay pending or explicitly blocked for editorial review.
No TDK requests or MongoDB writes occur here.
"""

import csv
from collections import Counter
import hashlib
import json
from pathlib import Path

if __package__:
    from .orbit_zemberek_candidates import normalize
else:
    from orbit_zemberek_candidates import normalize

ROOT = Path(__file__).resolve().parents[1]
WORDS = ROOT / "words"
POOL = ROOT / "backend/src/test/resources/battle/pool"
SOURCE = "orbit-battle-pool-zemberek-v2"
REVIEW_FIELDS = ["word", "pos", "cefrSuggestion", "decision", "reason",
                 "battlePuzzleCount", "clueAvailable"]
SELECTED_FIELDS = ["word", "pos", "cefrLevel", "source"]


def rows_from_tsv(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def write_tsv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, delimiter="\t",
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def battle_usage(directory):
    usage = Counter()
    files = sorted(directory.glob("*.json"))
    if not files:
        raise ValueError("Paketli Battle bölümü bulunamadı")
    for path in files:
        level = json.loads(path.read_text(encoding="utf-8"))["level"]
        solution = level["solution"]
        for item in level["words"]:
            usage["".join(solution[index] for index in item["cells"])] += 1
    return usage, len(files)


def clue_valid(word, clue):
    return (isinstance(clue, str) and 8 <= len(clue.strip()) <= 180
            and word not in normalize(clue))


def classify(word, cefr, clue, puzzle_count, excluded, conflicted):
    if word in excluded:
        return "blocked", "explicit_exclusion"
    if word in conflicted:
        return "pending", "cefr_conflict"
    if puzzle_count and cefr in {"A1", "A2", "B1", "B2", "C1"} and clue_valid(word, clue):
        return "selected", "existing_battle_pool_clue_and_cefr"
    if cefr:
        return "pending", "cefr_draft_only"
    return "pending", "zemberek_only"


def main():
    candidates = rows_from_tsv(WORDS / "zemberek-candidates.tsv")
    if len({row["word"] for row in candidates}) != len(candidates):
        raise ValueError("Aday listesinde yinelenen kelime var")
    draft = {row["word"]: row["cefrLevel"] for row in rows_from_tsv(
        WORDS / "orbit-a1-c1-draft.tsv")}
    conflicted = {row["word"] for row in rows_from_tsv(
        WORDS / "orbit-a1-c1-conflicts.tsv")}
    excluded = {line.strip() for line in (WORDS / "orbit-a1-c1-excluded.txt")
                .read_text(encoding="utf-8").splitlines()
                if line.strip() and not line.startswith("#")}
    clues = json.loads((WORDS / "battle-clues.json").read_text(encoding="utf-8"))
    usage, pool_files = battle_usage(POOL)
    decisions, selected = [], []
    reasons = Counter()
    for row in candidates:
        word = row["word"]
        cefr = draft.get(word, "")
        clue = clues.get(word)
        decision, reason = classify(word, cefr, clue, usage[word], excluded, conflicted)
        reasons[reason] += 1
        decisions.append({"word": word, "pos": row["pos"],
                          "cefrSuggestion": cefr, "decision": decision,
                          "reason": reason, "battlePuzzleCount": usage[word],
                          "clueAvailable": "yes" if clue_valid(word, clue) else "no"})
        if decision == "selected":
            selected.append({"word": word, "pos": row["pos"],
                             "cefrLevel": cefr, "source": SOURCE})
    write_tsv(WORDS / "zemberek-review-decisions.tsv", REVIEW_FIELDS, decisions)
    write_tsv(WORDS / "orbit-reviewed-v2.tsv", SELECTED_FIELDS, selected)
    report = {"candidateCount": len(candidates), "selectedForImport": len(selected),
              "pending": sum(row["decision"] == "pending" for row in decisions),
              "blocked": sum(row["decision"] == "blocked" for row in decisions),
              "reasons": dict(sorted(reasons.items())), "battlePoolFiles": pool_files,
              "battlePoolWords": len(usage), "tdkRequests": 0,
              "selectedSourceSha256": hashlib.sha256(
                  (WORDS / "orbit-reviewed-v2.tsv").read_bytes()).hexdigest()}
    (WORDS / "zemberek-review-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    return report


if __name__ == "__main__":
    main()
