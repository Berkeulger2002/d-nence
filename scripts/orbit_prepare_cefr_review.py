#!/usr/bin/env python3
"""Build a CEFR review file from the local Orbit words and review candidates.

Zipf bands and older CEFR drafts are suggestions, never final CEFR labels.
Only the user-provided reference levels or existing confirmed labels fill cefrLevel.
"""

import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.orbit_activate_zemberek_pool import DEFAULT_URI, local_uri
from scripts.orbit_build_zemberek_pool import source_words

ROOT = Path(__file__).resolve().parents[1]
POS_MAP = {"Noun": "isim", "Verb": "fiil", "Adj": "sıfat", "Adv": "zarf",
           "Postp": "edat", "Conj": "bağlaç", "Pron": "zamir", "Interj": "ünlem",
           **{value: value for value in ("isim", "fiil", "sıfat", "zarf", "edat",
                                         "bağlaç", "zamir", "ünlem")}}
SPECIAL_POS = {"DÖRT": "sıfat", "EĞER": "bağlaç", "GÖRE": "edat", "KİM": "zamir"}
LOWER = str.maketrans("ABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZÂÎÛ",
                      "abcçdefgğhıijklmnoöprsştuüvyzâîû")


def tr_lower(word):
    return word.translate(LOWER).lower()


def initial_band(zipf):
    if zipf == 0:
        return "NO_DATA"
    if zipf >= 4.8:
        return "A1"
    if zipf >= 4.1:
        return "A2"
    if zipf >= 3.4:
        return "B1"
    if zipf >= 2.6:
        return "B2"
    if zipf >= 1.8:
        return "C1"
    return "C2_DROP"


def draft_levels():
    with (ROOT / "words/orbit-a1-c1-draft.tsv").open(
            encoding="utf-8-sig", newline="") as handle:
        draft = {row["word"]: row["cefrLevel"]
                 for row in csv.DictReader(handle, delimiter="\t")}
    with (ROOT / "words/orbit-a1-c1-conflicts.tsv").open(
            encoding="utf-8-sig", newline="") as handle:
        conflicts = {row["word"] for row in csv.DictReader(handle, delimiter="\t")}
    return {word: level for word, level in draft.items() if word not in conflicts}


def review_flags(path):
    source = json.loads(path.read_text(encoding="utf-8"))
    flags = defaultdict(list)
    for reason, entries in source.items():
        if not isinstance(entries, list):
            raise ValueError(f"İnceleme listesi geçersiz: {reason}")
        for entry in entries:
            if isinstance(entry, str):
                flags[entry].append({"reason": reason})
            elif isinstance(entry, list) and len(entry) >= 2:
                for word in entry:
                    flags[word].append({"reason": reason,
                                        "relatedWords": [other for other in entry
                                                         if other != word]})
            else:
                raise ValueError(f"İnceleme girdisi geçersiz: {reason}")
    return flags


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mongo-uri", default=DEFAULT_URI)
    parser.add_argument("--review", type=Path,
                        default=ROOT / "words/orbit_review_candidates.json")
    parser.add_argument("--output", type=Path,
                        default=ROOT / "words/orbit_cefr_review.json")
    args = parser.parse_args(argv)
    try:
        from wordfreq import zipf_frequency
    except ImportError as error:
        raise RuntimeError("wordfreq kurulmalı: pip install wordfreq") from error
    from pymongo import MongoClient

    flags = review_flags(args.review)
    drafts = draft_levels()
    references = {row["word"]: row["cefrLevel"] for row in json.loads(
        (ROOT / "words/orbit_cefr_reference_levels.json").read_text(encoding="utf-8"))}
    zemberek = source_words((ROOT / "words/sources/zemberek/master-dictionary.dict")
                            .read_text(encoding="utf-8"))
    with MongoClient(local_uri(args.mongo_uri), serverSelectionTimeoutMS=5000) as client:
        docs = list(client.get_default_database().words.find(
            {"langCode": "tr"}, {"word": 1, "cefrLevel": 1, "classificationConfidence": 1, "status": 1, "pos": 1, "_id": 0}))
    names = {doc["word"] for doc in docs}
    if not references.keys() <= names:
        raise ValueError("Referans kelime MongoDB'de bulunamadı")
    if not flags.keys() <= names:
        missing = sorted(flags.keys() - names)
        raise ValueError(f"İnceleme adayı MongoDB'de yok: {missing[:10]}")
    rows = []
    for doc in sorted(docs, key=lambda item: item["word"]):
        word = doc["word"]
        zipf = round(zipf_frequency(tr_lower(word), "tr", wordlist="best"), 2)
        raw_pos = (doc.get("pos") or "").split(",")[0]
        if not raw_pos:
            raw_pos = next(iter(sorted(zemberek.get(word, []))), "")
        pos = SPECIAL_POS.get(word) or POS_MAP.get(raw_pos)
        if pos is None:
            raise ValueError(f"Sözcük türü belirlenemedi: {word} ({raw_pos})")
        level = references.get(word) or (doc.get("cefrLevel")
                if doc.get("classificationConfidence") not in {"low", "medium"} else None)
        status = "blocked" if level == "C2_DROP" else doc.get("status")
        rows.append({"word": word, "pos": pos, "cefrLevel": level,
                     "zipf": zipf, "freq_hint": initial_band(zipf),
                     "draft_suggestion": drafts.get(word),
                     "review_flags": flags.get(word, []),
                     "status": status})
    output = {"meta": {"createdAt": datetime.now(timezone.utc).isoformat(),
                       "total": len(rows), "confirmedCefr": sum(bool(row["cefrLevel"])
                                                        for row in rows),
                       "instruction": "freq_hint ve draft_suggestion kesin CEFR degildir; cefrLevel editor tarafindan doldurulur."},
              "words": rows}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
    print(json.dumps({"output": str(args.output), "words": len(rows),
                      "flags": sum(bool(row["review_flags"]) for row in rows),
                      "draftSuggestions": sum(bool(row["draft_suggestion"]) for row in rows),
                      "freqHints": dict(Counter(row["freq_hint"] for row in rows))},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
