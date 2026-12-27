"""Place approved words into intersecting board slots."""

def make_board(template, rng, words_by_length, tiers=None, target=None):
    family, cols, rows, slots = template
    chosen = [None] * len(slots)
    letters = {}
    if target is not None:
        words_by_length = {
            length: tuple(word for word in words if tiers.get(word) in target)
            for length, words in words_by_length.items()
        }
    visited = 0

    # Sıradaki yuvaya uygun kelimeyi dener; devamı tıkanırsa seçimi geri alır.
    def fill(index):
        nonlocal visited
        visited += 1
        if visited > 15000:
            return False
        if index == len(slots):
            return target is None or counts == target

        _, coords = slots[index]
        options = list(words_by_length.get(len(coords), ()))
        rng.shuffle(options)

        for word in options:
            if word in chosen:
                continue
            if target is not None:
                tier = tiers.get(word)
                if tier not in target or counts[tier] >= target[tier]:
                    continue

            if any(
                    point in letters and letters[point] != letter
                    for point, letter in zip(coords, word)
            ):
                continue

            added = [
                point for point in coords
                if point not in letters
            ]

            for point, letter in zip(coords, word):
                letters[point] = letter

            chosen[index] = word
            if target is not None:
                counts[tier] += 1

            if fill(index + 1):
                return True

            chosen[index] = None
            if target is not None:
                counts[tier] -= 1

            for point in added:
                del letters[point]

        return False

    counts = {tier: 0 for tier in target} if target is not None else None
    if not fill(0):
        return None

    positions = sorted(
        letters,
        key=lambda point: (point[1], point[0]),
    )
    ids = {
        point: index
        for index, point in enumerate(positions)
    }

    cells = [
        {"id": ids[point], "x": point[0], "y": point[1]}
        for point in positions
    ]

    words = [
        {
            "dir": direction,
            "cells": [ids[point] for point in coords],
        }
        for direction, coords in slots
    ]
    words.sort(key=lambda word: (
        word["cells"][0], word["dir"] == "V"
    ))
    for index, word in enumerate(words):
        word["id"] = index

    solution = [letters[point] for point in positions]

    return family, cols, rows, cells, words, solution
