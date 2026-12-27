#!/usr/bin/env python3
"""Package reviewed seven-word Battle candidates with their owl clues."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generator.battle import check_battle_candidate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidates", type=Path, required=True)
    parser.add_argument("--clues", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--date", default="2026-12-21")
    args = parser.parse_args()

    if args.candidates.is_dir():
        candidates = [json.loads(path.read_text(encoding="utf-8"))
                      for path in sorted(args.candidates.glob("*.json"))]
    else:
        candidates = json.loads(args.candidates.read_text(encoding="utf-8"))
    clues = json.loads(args.clues.read_text(encoding="utf-8"))
    if len(candidates) != 100:
        parser.error("Battle havuzu tam 100 aday içermeli")
    if args.output.exists() and any(args.output.glob("*.json")):
        parser.error("Çıkış dizini boş olmalı; eski havuzla karıştırma")

    packages = []
    shapes = set()
    puzzles = set()
    for index, candidate in enumerate(candidates, start=1):
        words = check_battle_candidate(candidate)
        if len(words) != 7 or candidate["cols"] != 6 or candidate["rows"] != 6:
            parser.error(f"Aday {index} tam 7 kelimelik 6×6 Battle seviyesi değil")
        if candidate["shapeHash"] in shapes or candidate["puzzleHash"] in puzzles:
            parser.error(f"Aday {index} başka bir seviyeyi tekrarlıyor")
        shapes.add(candidate["shapeHash"])
        puzzles.add(candidate["puzzleHash"])

        word_clues = []
        for word in words:
            clue = clues.get(word)
            if not isinstance(clue, str) or not 8 <= len(clue.strip()) <= 180:
                parser.error(f"{word} için 8–180 karakterlik ipucu gerekli")
            word_clues.append(clue.strip())
        if len(set(word_clues)) != 7:
            parser.error(f"Aday {index} içinde aynı ipucu iki kelimeye verilmiş")

        level = {key: candidate[key] for key in
                 ("schemaVersion", "langCode", "cols", "rows", "cells", "words",
                  "solution", "start", "par")}
        level.update(puzzleId=index, date=args.date, revision=1,
                     templateId="battle-freeform", budget=candidate["par"] + 5)
        packages.append({"puzzleHash": candidate["puzzleHash"],
                         "shapeHash": candidate["shapeHash"], "level": level,
                         "clues": word_clues})

    args.output.mkdir(parents=True, exist_ok=True)
    for index, package in enumerate(packages, start=1):
        (args.output / f"battle-{index:03}.json").write_text(
            json.dumps(package, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
    print(f"{len(packages)} Battle seviyesi yazıldı: {args.output}")


if __name__ == "__main__":
    main()
