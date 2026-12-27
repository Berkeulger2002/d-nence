#!/usr/bin/env python3
"""Look up one editor-selected missing meaning for local review only.

The response stays in ignored .cache/tdk and is never imported into MongoDB or
published to players by this tool. Production use requires a content-use decision.
"""

import argparse
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import unicodedata
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
ALPHABET = set("ABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZ")
UPPER = str.maketrans({"i": "İ", "ı": "I"})
LOWER = str.maketrans({"I": "ı", "İ": "i"})


def normalize(word):
    return unicodedata.normalize("NFC", word.strip().translate(UPPER).upper())


def selected_missing(path, word):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return any(normalize(row.get("word") or "") == word
                   and row.get("meaningStatus", "").strip().lower() == "missing"
                   and row.get("selected", "").strip().lower() == "yes"
                   for row in csv.DictReader(handle, delimiter="\t"))


def parse_meanings(payload, word):
    if not isinstance(payload, list):
        raise ValueError("TDK beklenen giriş listesini döndürmedi")
    matches = [item for item in payload if isinstance(item, dict)
               and normalize(item.get("madde_duz") or item.get("madde") or "") == word]
    meanings = []
    for item in matches:
        for value in item.get("anlamlarListe") or []:
            if isinstance(value, dict) and isinstance(value.get("anlam"), str):
                meaning = value["anlam"].strip()
                if meaning and meaning not in meanings:
                    meanings.append(meaning)
    if not meanings:
        raise ValueError("TDK bu kelime için eşleşen anlam döndürmedi")
    return meanings


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--word", required=True, help="Tek bir kelime")
    parser.add_argument("--selected", type=Path, default=ROOT / "words/tdk-selected.tsv")
    parser.add_argument("--cache-dir", type=Path, default=ROOT / ".cache/tdk")
    parser.add_argument("--allow-network", action="store_true",
                        help="Önbellekte yoksa TDK'ye bir adet istek gönder")
    args = parser.parse_args(argv)
    word = normalize(args.word)
    if not 3 <= len(word) <= 6 or any(letter not in ALPHABET for letter in word):
        parser.error("Orbit için 3–6 harfli Türkçe kelime gerekli")
    if not selected_missing(args.selected, word):
        parser.error("Kelime selected=yes ve meaningStatus=missing olarak seçilmemiş")
    cache_file = args.cache_dir / f"{word}.json"
    if cache_file.exists():
        record = json.loads(cache_file.read_text(encoding="utf-8"))
        if record.get("word") != word or not isinstance(record.get("meanings"), list):
            parser.error("Önbellek kaydı kelimeyle eşleşmiyor")
        print(json.dumps({"word": word, "cache": str(cache_file),
                          "meanings": len(record["meanings"]), "source": "cache"},
                         ensure_ascii=False))
        return 0
    if not args.allow_network:
        parser.error("Önbellekte kayıt yok; tek sorgu için --allow-network gerekli")
    search_word = word.translate(LOWER).lower()
    url = "https://sozluk.gov.tr/gts?ara=" + quote(search_word)
    request = Request(url, headers={"User-Agent": "OrbitWordReview/1.0"})
    with urlopen(request, timeout=10) as response:
        payload = json.load(response)
    meanings = parse_meanings(payload, word)
    record = {"word": word, "source": "TDK Güncel Türkçe Sözlük",
              "sourceUrl": url, "fetchedAt": datetime.now(timezone.utc).isoformat(),
              "status": "editor_review_only", "meanings": meanings}
    args.cache_dir.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n",
                          encoding="utf-8")
    print(json.dumps({"word": word, "cache": str(cache_file),
                      "meanings": len(meanings), "source": "TDK"}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
