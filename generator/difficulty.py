"""Word difficulty labels and the requested board composition."""

CEFR_TO_TIER = {"A1": 1, "A2": 1, "B1": 2, "B2": 2, "C1": 3, "C2_DROP": None}
TARGETS = {5: {1: 2, 2: 2, 3: 1}, 7: {1: 2, 2: 3, 3: 2}}


def word_tier(item):
    cefr = item.get("cefrLevel")
    if cefr is not None:
        if cefr not in CEFR_TO_TIER:
            raise ValueError(f"Geçersiz A1–C1/C2_DROP etiketi: {cefr}")
        return CEFR_TO_TIER[cefr]
    tier = item.get("tier")
    return tier if type(tier) is int and 1 <= tier <= 3 else None
