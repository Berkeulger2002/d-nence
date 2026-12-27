#!/usr/bin/env python3
"""Build the 2-7 letter Orbit review pool from pinned GDD 10.3 sources.

This is an internal candidate pool. It never contacts TDK or approves words.
Frequency rank prioritizes review; it does not remove unranked candidates.
"""

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
ZEMBEREK = ROOT / "words/sources/zemberek"
FREQUENCY = ROOT / "words/sources/frequencywords/tr_50k.txt"
SOURCE_ID = "zemberek-gdd-2-7-v3"
EXPECTED = {
    "master-dictionary.dict": "7d4d4eaf9e9d1a337f8b75fdac4c7d8fc82ee24aa138af5221f7514ae527a01f",
    "tdk-obsolete.dict": "7dbc9047d1218ef3e70d6cb030a47068ac46533ff13f8191a4fdee4fed7f8bb5",
    "proper.dict": "94b0974ce96ecf39fabd2ece92de1882c2da8e91c79891bcdc08fc1a63d262cf",
    "person-names.dict": "d0089516ce21ccd20b223f302bc61c978693af22eb232675d6a649cb9cff3eb8",
    "locations-tr.dict": "01022ab1b08225ffb708f31f00bb0d261469ced6ca7d072c712c418b6589ef83",
    "abbreviations.dict": "cb1b46b08f7ea5bf4ca9efb682929a3c599feac16a17c4a169513a026c04c610",
    "tr_50k.txt": "480192844e7fdfe9591bbf0b9cfbb96ed5751cfbba7024fd45d8cb7508e07d5c",
}
EXCLUSIONS = ("tdk-obsolete.dict", "proper.dict", "person-names.dict",
              "locations-tr.dict", "abbreviations.dict")
ALPHABET = set("ABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZ")
UPPER = str.maketrans({"i": "İ", "ı": "I", "â": "A", "î": "İ", "û": "U",
                       "Â": "A", "Î": "İ", "Û": "U"})
POS_ALLOWED = {"Noun", "Adj", "Adv", "Verb"}
FIELDS = ("word", "length", "pos", "rank", "tier", "source",
          "reviewStatus", "gddRankEligible")
EXCLUDED_FIELDS = ("word", "length", "pos", "exclusionSources")


def normalize(value):
    return unicodedata.normalize("NFC", value.strip().translate(UPPER).upper())


def lemma(line):
    return line.strip().split(" [", 1)[0]


def lexical(word):
    return 2 <= len(word) <= 7 and all(char in ALPHABET for char in word)


def part_of_speech(line):
    head = lemma(line)
    attributes = line.partition(" [")[2].removesuffix("]")
    tag = next((part.strip()[2:] for part in attributes.split(";")
                if part.strip().startswith("P:")), None)
    if tag is None:
        return "Verb" if head.lower().endswith(("mak", "mek")) else "Noun"
    return tag.split(",", 1)[0].strip()


def source_text(path):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != EXPECTED[path.name]:
        raise ValueError(f"Sabit kaynak dosyası değişmiş: {path}")
    return path.read_text(encoding="utf-8")


def source_words(contents):
    words = defaultdict(set)
    for line in contents.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        word = normalize(lemma(line))
        pos = part_of_speech(line)
        if lexical(word) and pos in POS_ALLOWED:
            words[word].add(pos)
    return words


def exclusion_words(contents):
    return {normalize(lemma(line)) for line in contents.splitlines()
            if line.strip() and not line.lstrip().startswith("#")}


def frequency_ranks(contents):
    ranks = {}
    for rank, line in enumerate(contents.splitlines(), 1):
        token, _, count = line.rpartition(" ")
        if not token or not count.isdigit():
            raise ValueError(f"Sıklık satırı geçersiz: {rank}")
        ranks.setdefault(normalize(token), rank)
    return ranks


def tier_for(rank):
    if rank is None or rank > 30000:
        return ""
    if rank <= 5000:
        return 1
    if rank <= 15000:
        return 2
    return 3


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
                        default=ROOT / "words/orbit-zemberek-2-7-candidates.tsv")
    parser.add_argument("--report", type=Path,
                        default=ROOT / "words/orbit-zemberek-2-7-report.json")
    parser.add_argument("--excluded-output", type=Path,
                        default=ROOT / "words/orbit-zemberek-2-7-excluded.tsv")
    args = parser.parse_args(argv)

    words = source_words(source_text(ZEMBEREK / "master-dictionary.dict"))
    exclusions = {name: exclusion_words(source_text(ZEMBEREK / name))
                  for name in EXCLUSIONS}
    blocked = {line.strip() for line in
               (ROOT / "words/orbit-a1-c1-excluded.txt").read_text(encoding="utf-8").splitlines()
               if line.strip() and not line.startswith("#")}
    ranks = frequency_ranks(source_text(FREQUENCY))
    excluded = set(blocked)
    for group in exclusions.values():
        excluded.update(group)

    rows = []
    excluded_rows = []
    for word, parts in sorted(words.items()):
        if word in excluded:
            reasons = [name for name, group in exclusions.items() if word in group]
            if word in blocked:
                reasons.append("orbit-a1-c1-excluded.txt")
            excluded_rows.append({"word": word, "length": len(word),
                                  "pos": ",".join(sorted(parts)),
                                  "exclusionSources": ",".join(reasons)})
            continue
        rank = ranks.get(word)
        tier = tier_for(rank)
        rows.append({"word": word, "length": len(word),
                     "pos": ",".join(sorted(parts)), "rank": rank or "",
                     "tier": tier, "source": SOURCE_ID,
                     "reviewStatus": "pending",
                     "gddRankEligible": "yes" if tier else "no"})

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, delimiter="\t",
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    args.excluded_output.parent.mkdir(parents=True, exist_ok=True)
    with args.excluded_output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=EXCLUDED_FIELDS, delimiter="\t",
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(excluded_rows)

    report = {
        "source": SOURCE_ID,
        "sourceCommits": {"zemberek": "62ed4bdf448441e4e4d41309073de860d423db03",
                          "frequencyWords": "525f9b560de45753a5ea01069454e72e9aa541c6"},
        "sourceSha256": EXPECTED,
        "beforeExclusions": len(words),
        "exclusionHits": {name: len(set(words) & group)
                          for name, group in exclusions.items()},
        "excludedUnion": len(set(words) & excluded),
        "excludedOutputSha256": hashlib.sha256(args.excluded_output.read_bytes()).hexdigest(),
        "candidateCount": len(rows),
        "byLength": dict(sorted(Counter(str(row["length"]) for row in rows).items())),
        "byTier": dict(sorted(Counter(str(row["tier"] or "unranked") for row in rows).items())),
        "gddRankEligible": sum(row["gddRankEligible"] == "yes" for row in rows),
        "tdkRequests": 0,
        "outputSha256": hashlib.sha256(args.output.read_bytes()).hexdigest(),
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
