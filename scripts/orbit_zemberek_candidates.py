#!/usr/bin/env python3
"""Create review-only Orbit candidates from the pinned Zemberek dictionary.

No word is approved or added to MongoDB by this command. `cefrSuggestion` is
copied from the project's existing draft only to help editors prioritize.
"""

import argparse
import csv
import hashlib
import json
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DICTIONARY = ROOT / "words/sources/zemberek/master-dictionary.dict"
EXISTING = ROOT / "words/orbit-curated-v1.tsv"
CEFR_DRAFT = ROOT / "words/orbit-a1-c1-draft.tsv"
EXPECTED_SHA256 = "7d4d4eaf9e9d1a337f8b75fdac4c7d8fc82ee24aa138af5221f7514ae527a01f"
SOURCE_ID = "zemberek-62ed4bd"
ALPHABET = set("ABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZ")
ALLOWED_POS = {"Noun", "Adj", "Adv"}
UPPER = str.maketrans({"i": "İ", "ı": "I"})
FIELDS = ["word", "pos", "cefrSuggestion", "source", "reviewStatus"]


def normalize(value):
    return unicodedata.normalize("NFC", value.strip().translate(UPPER).upper())


def read_tsv_words(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return {normalize(row["word"]) for row in csv.DictReader(handle, delimiter="\t")
                if row.get("word", "").strip()}


def read_cefr_draft(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return {normalize(row["word"]): row["cefrLevel"]
                for row in csv.DictReader(handle, delimiter="\t")
                if row.get("word", "").strip() and row.get("cefrLevel", "") in
                {"A1", "A2", "B1", "B2", "C1"}}


def parse_dictionary(contents):
    words = {}
    eligible_entries = 0
    for raw in contents.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        lemma, _, attributes = line.partition(" [")
        tags = [part.strip() for part in attributes.removesuffix("]").split(";")]
        pos = next((tag[2:].split(",", 1)[0].strip()
                    for tag in tags if tag.startswith("P:")), "Noun")
        word = normalize(lemma)
        if (pos not in ALLOWED_POS or not 3 <= len(word) <= 6
                or any(letter not in ALPHABET for letter in word)):
            continue
        eligible_entries += 1
        words.setdefault(word, set()).add(pos)
    return words, eligible_entries


def existing_from_mongo(uri):
    try:
        from pymongo import MongoClient
    except ImportError as error:
        raise RuntimeError("Mongo karşılaştırması için PyMongo kurulmalı") from error
    with MongoClient(uri, serverSelectionTimeoutMS=5000) as client:
        database = client.get_default_database()
        return {normalize(row["word"]) for row in database["words"].find(
            {"langCode": "tr"}, {"word": 1, "_id": 0}) if row.get("word")}


def write_tsv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, delimiter="\t",
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dictionary", type=Path, default=DICTIONARY)
    parser.add_argument("--existing", type=Path, action="append",
                        help="Ek karşılaştırma TSV dosyası; varsayılan kürasyon listesi daima kullanılır")
    parser.add_argument("--mongo-uri", help="Mevcut words koleksiyonunu yalnız okumak için")
    parser.add_argument("--output", type=Path, default=ROOT / "words/zemberek-candidates.tsv")
    parser.add_argument("--first-batch", type=Path, default=ROOT / "words/zemberek-review-a1.tsv")
    parser.add_argument("--report", type=Path, default=ROOT / "words/zemberek-report.json")
    args = parser.parse_args(argv)

    raw = args.dictionary.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != EXPECTED_SHA256:
        parser.error("Zemberek dosyası beklenen sabit sürümle eşleşmiyor")
    words, eligible_entries = parse_dictionary(raw.decode("utf-8"))
    existing = read_tsv_words(EXISTING)
    for path in args.existing or ():
        existing.update(read_tsv_words(path))
    if args.mongo_uri:
        existing.update(existing_from_mongo(args.mongo_uri))
    cefr = read_cefr_draft(CEFR_DRAFT)
    candidates = [{"word": word, "pos": ",".join(sorted(pos)),
                   "cefrSuggestion": cefr.get(word, ""), "source": SOURCE_ID,
                   "reviewStatus": "pending"}
                  for word, pos in sorted(words.items()) if word not in existing]
    first_batch = [row for row in candidates if row["cefrSuggestion"] == "A1"]
    write_tsv(args.output, candidates)
    write_tsv(args.first_batch, first_batch)
    report = {"sourceCommit": "62ed4bdf448441e4e4d41309073de860d423db03",
              "sourceSha256": digest, "eligibleEntries": eligible_entries,
              "uniqueEligibleWords": len(words), "existingCompared": len(existing),
              "overlap": len(words.keys() & existing),
              "newPendingCandidates": len(candidates), "a1ReviewBatch": len(first_batch),
              "autoApproved": 0, "tdkRequests": 0}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
