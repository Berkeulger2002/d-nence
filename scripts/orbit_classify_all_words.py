#!/usr/bin/env python3
"""Assign provisional game CEFR bands to every Orbit review row.

This combines user references, earlier draft labels, topical examples,
word form/POS, exclusion and spelling signals, and Zipf as a fallback.
It is an estimate for game balancing, not a validated CEFR assessment.
"""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TIERS = {"A1": 1, "A2": 1, "B1": 2, "B2": 2, "C1": 3, "C2_DROP": None}
TOPIC = {
    "A1": set("EV ANNE BABA ABLA ABİ KARDEŞ SU YEMEK ELMA ARMUT MUZ PEYNİR YUMURTA ŞEKER TUZ EKMEK SÜT ÇAY KAHVE MASA SANDALYE KAPI PENCERE YATAK ODA EVET HAYIR GÜN GECE BUGÜN YARIN DÜN SAAT YIL AY GÜNEŞ KEDİ KÖPEK ÇOCUK BEBEK OKUL KİTAP KALEM ÇANTA KIRMIZI MAVİ YEŞİL SARI BÜYÜK KÜÇÜK İYİ KÖTÜ SICAK SOĞUK".split()),
    "A2": set("ABAJUR ACIKMAK ACIMAK ADAPTÖR OTOBÜS MARKET MUTFAK BİLET ECZANE KOMŞU YAĞMUR ŞEMSİYE TENCERE SÜZGEÇ KEVGİR BUZDOLABI FIRIN TABAK BARDAK ÇATAL BIÇAK KAŞIK BANYO HASTANE DOKTOR İLAÇ REÇETE DURAK TAKSİ TREN UÇAK İSTASYON CADDE SOKAK MAHALLE ALIŞVERİŞ TATİL OTEL PANSİYON RÜZGAR BULUT KAR YAĞIŞ MEYVE SEBZE ÇORBA KAHVALTI AKŞAM BAVUL".split()),
    "B1": set("ABDEST ABAKÜS ACENTE AKIL AKMAK DENEYİM SORUN ÖNERİ TAHMİN STRES BAŞARI ŞİRKET TOPLUM İŞÇİ MÜDÜR EĞİTİM İLETİŞİM İLİŞKİ DUYGU DÜŞÜNCE GÖRÜŞ HABER MEDYA KARAR PLAN HEDEF ETKİ SONUÇ NEDEN ÇÖZÜM SÜREÇ DAVRANIŞ FIRSAT ALIŞKANLIK SORUMLULUK".split()),
    "B2": set("ANAYASA ANALOJİ MAHKEME MEVZUAT KANUN SAVCI DAVA SUÇ CEZA YARGI KARARNAME ÇELİŞKİ GİRİŞİM İVME ÖNGÖRÜ KAVRAM MEŞRU SOYUT ÖZGÜN YASA HUKUK EKONOMİ ENFLASYON STRATEJİ ANALİZ ELEŞTİRİ KANIT VERİ KURAM VARSAYIM YÖNTEM İLKE POLİTİKA REFORM KRİZ DÖNÜŞÜM YATIRIM TİCARET ARAŞTIRMA BULGU".split()),
    "C1": set("AFORİZM HUSUMET İZDÜŞÜM İTİDAL MÜPHEM TEVAZU TEZAT ŞAİBE ZİNHAR MÜTEVAZI MÜTEVAZİ MÜLAHAZA MÜTEAKİP MÜTEMADİYEN MÜNFERİT MÜTEŞEBBİS MÜŞAHEDE MÜTEVAZİN MÜLAKAT".split()),
}
TECHNICAL = ("LOJİ", "GRAFİ", "GRAF", "SKOP", "SKOPİ", "PATİ", "TOMİ",
             "METRİ", "FONİ", "FOBİ", "İTİF", "İTİS", "İZM")
NARROW_TECHNICAL = ("GRAFİ", "SKOPİ", "PATİ", "TOMİ", "METRİ", "FONİ", "İTİF", "İTİS")
SUSPICIOUS = {"possible_plurals_lar_ler", "double_vowels_check", "non_standard_chars"}


def curated_tiers():
    with (ROOT / "words/orbit-curated-v1.tsv").open(encoding="utf-8-sig", newline="") as f:
        return {row["word"]: int(row["tier"]) for row in csv.DictReader(f, delimiter="\t")}


def excluded_words():
    path = ROOT / "words/orbit-a1-c1-excluded.txt"
    return {line.strip() for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.startswith("#")}


def classify(row, curated, excluded):
    word = row["word"]
    if row.get("cefrLevel") in TIERS:
        return row["cefrLevel"], "user_reference_or_confirmed"
    if word in excluded:
        return "C2_DROP", "explicit_exclusion"
    for level, words in TOPIC.items():
        if word in words:
            return level, "topic_example"
    draft = row.get("draft_suggestion")
    if draft in TIERS and draft != "C2_DROP":
        return draft, "earlier_cefr_draft"
    zipf = row["zipf"]
    reasons = {flag["reason"] for flag in row["review_flags"]}
    if zipf == 0 and reasons & SUSPICIOUS:
        return "C2_DROP", "spelling_review_and_no_frequency"
    if zipf == 0 and word.endswith(NARROW_TECHNICAL):
        return "C2_DROP", "technical_form_and_no_frequency"
    if word in curated:
        tier = curated[word]
        if tier == 1:
            return ("A1" if zipf >= 4.8 else "A2"), "legacy_curated_and_frequency"
        return ("B1" if zipf >= 3.4 else "B2"), "legacy_curated_and_frequency"
    if zipf == 0:
        return ("B2" if row["pos"] in {"fiil", "zarf", "bağlaç", "edat", "zamir", "ünlem"}
                else "C1"), "dictionary_pos_no_frequency"
    level = row["freq_hint"]
    if level == "C2_DROP":
        return "C1", "low_frequency_dictionary_word"
    if word.endswith(TECHNICAL) and level in {"A1", "A2", "B1"}:
        return "B2", "technical_form_adjustment"
    return level, "frequency_with_dictionary_pos"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "words/orbit_cefr_review.json")
    parser.add_argument("--output", type=Path, default=ROOT / "words/orbit_cefr_classified.json")
    args = parser.parse_args(argv)
    data = json.loads(args.input.read_text(encoding="utf-8"))
    curated, excluded = curated_tiers(), excluded_words()
    output = []
    for source in data["words"]:
        level, basis = classify(source, curated, excluded)
        row = dict(source)
        row.update({"cefrLevel": level, "tier": TIERS[level],
                    "status": "blocked" if level == "C2_DROP" else "ok",
                    "classificationBasis": basis,
                    "classificationConfidence": "confirmed" if basis == "user_reference_or_confirmed"
                    else "medium" if basis in {"topic_example", "earlier_cefr_draft"}
                    else "low"})
        output.append(row)
    if len(output) != len(data["words"]) or len({r["word"] for r in output}) != len(output):
        raise ValueError("Satır sayısı veya kelime benzersizliği bozuldu")
    if [r["word"] for r in output] != [r["word"] for r in data["words"]]:
        raise ValueError("Kelime sırası veya yazımı değişti")
    result = {"meta": {**data["meta"], "total": len(output),
                       "classification": "provisional game CEFR estimate",
                       "confirmedCefr": sum(r["classificationConfidence"] == "confirmed"
                                            for r in output)}, "words": output}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
    print(json.dumps({"total": len(output),
                      "levels": dict(Counter(r["cefrLevel"] for r in output)),
                      "basis": dict(Counter(r["classificationBasis"] for r in output))},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
