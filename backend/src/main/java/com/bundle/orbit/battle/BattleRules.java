package com.bundle.orbit.battle;

import com.bundle.orbit.level.LevelPayload;
import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;

/** Server-authoritative scoring; the client never supplies points or a solution. */
public final class BattleRules {
    private BattleRules() {
    }

    public static Award score(LevelPayload level, List<String> before,
                              List<String> after, int seat, BattleSettings settings) {
        return score(level, before, after, seat, settings, null, null, false);
    }

    public static Award score(LevelPayload level, List<String> before,
                              List<String> after, int seat, BattleSettings settings,
                              Instant deadlineAt, Instant now, boolean bot) {
        int letters = 0;
        for (int id = 0; id < after.size(); id++) {
            if (!before.get(id).equals(level.solution().get(id))
                    && after.get(id).equals(level.solution().get(id))) {
                letters++;
            }
        }
        int words = completedWords(level, before, after).size();
        int speedBonus = 0;
        if (letters > 0 && !bot && deadlineAt != null && now != null) {
            long elapsedMillis = Duration.between(
                    deadlineAt.minusSeconds(settings.turnSeconds()), now).toMillis();
            if (elapsedMillis <= 5_000) speedBonus = 2;
            else if (elapsedMillis <= 10_000) speedBonus = 1;
        }
        return new Award(seat, letters * settings.letterPoints()
                + words * settings.wordBonus() + speedBonus,
                letters, words, false, speedBonus);
    }

    static List<String> completedWords(LevelPayload level, List<String> before,
                                       List<String> after) {
        List<String> completed = new ArrayList<>();
        for (LevelPayload.Word word : level.words()) {
            boolean wasComplete = word.cells().stream()
                    .allMatch(id -> before.get(id).equals(level.solution().get(id)));
            boolean isComplete = word.cells().stream()
                    .allMatch(id -> after.get(id).equals(level.solution().get(id)));
            if (!wasComplete && isComplete) {
                completed.add(word.cells().stream().map(level.solution()::get)
                        .collect(java.util.stream.Collectors.joining()));
            }
        }
        return List.copyOf(completed);
    }

    public static boolean solved(LevelPayload level, List<String> letters) {
        return letters.equals(level.solution());
    }

    public static int winner(List<Integer> scores) {
        return scores.get(0).equals(scores.get(1)) ? -1
                : scores.get(0) > scores.get(1) ? 0 : 1;
    }

    public record Award(int seat, int points, int letters, int words,
                        boolean timeout, int speedBonus) {
    }
}
