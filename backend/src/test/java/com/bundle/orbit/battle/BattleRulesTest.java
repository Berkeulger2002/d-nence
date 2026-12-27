package com.bundle.orbit.battle;

import com.bundle.orbit.game.GameRules;
import com.bundle.orbit.level.LevelPayload;
import java.time.Instant;
import java.util.List;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

class BattleRulesTest {
    private static final BattleSettings SETTINGS = new BattleSettings(15, 2, 6);
    private static final LevelPayload LEVEL = new LevelPayload(1, 1, "2026-12-11", "tr",
            1, "test", 3, 3,
            List.of(new LevelPayload.Cell(0, 0, 0), new LevelPayload.Cell(1, 1, 0),
                    new LevelPayload.Cell(2, 2, 0), new LevelPayload.Cell(3, 1, 1),
                    new LevelPayload.Cell(4, 1, 2), new LevelPayload.Cell(5, 2, 2)),
            List.of(new LevelPayload.Word(0, LevelPayload.Direction.H, List.of(0, 1, 2)),
                    new LevelPayload.Word(1, LevelPayload.Direction.V, List.of(1, 3, 4))),
            List.of("C", "A", "T", "R", "E", "X"),
            List.of("C", "X", "T", "R", "E", "A"), 1, 2);

    @Test
    void crossingSwapScoresBothWordsButEachNewLetterOnce() {
        var after = GameRules.applySwap(LEVEL.start(), 1, 5);
        var award = BattleRules.score(LEVEL, LEVEL.start(), after, 0, SETTINGS);
        assertEquals(2, award.letters());
        assertEquals(2, award.words());
        assertEquals(List.of("CAT", "ARE"),
                BattleRules.completedWords(LEVEL, LEVEL.start(), after));
        assertEquals(16, award.points());
        assertEquals(0, BattleRules.score(LEVEL, after, after, 0, SETTINGS).points());
    }

    @Test
    void speedBonusRequiresCorrectLetterAndIsCappedPerMove() {
        var after = GameRules.applySwap(LEVEL.start(), 1, 5);
        Instant deadline = Instant.parse("2026-12-17T12:00:15Z");
        Instant start = deadline.minusSeconds(15);
        var fast = BattleRules.score(LEVEL, LEVEL.start(), after, 0, SETTINGS,
                deadline, start.plusSeconds(4), false);
        assertEquals(2, fast.speedBonus());
        assertEquals(18, fast.points());
        var middle = BattleRules.score(LEVEL, LEVEL.start(), after, 0, SETTINGS,
                deadline, start.plusSeconds(8), false);
        assertEquals(1, middle.speedBonus());
        assertEquals(17, middle.points());
        var slow = BattleRules.score(LEVEL, LEVEL.start(), after, 0, SETTINGS,
                deadline, start.plusSeconds(12), false);
        assertEquals(0, slow.speedBonus());
        assertEquals(16, slow.points());
        assertEquals(0, BattleRules.score(LEVEL, LEVEL.start(), after, 1, SETTINGS,
                deadline, start.plusSeconds(2), true).speedBonus());
        assertEquals(0, BattleRules.score(LEVEL, after, after, 0, SETTINGS,
                deadline, start.plusSeconds(2), false).speedBonus());
    }

    @Test
    void wrongSwapPersistsWithZeroPointsAndLockedCellsCannotMove() {
        var after = GameRules.applySwap(LEVEL.start(), 1, 5);
        var wrongLevel = new LevelPayload(1, 2, "2026-12-11", "tr", 1, "test",
                4, 1, List.of(new LevelPayload.Cell(0, 0, 0),
                new LevelPayload.Cell(1, 1, 0), new LevelPayload.Cell(2, 2, 0),
                new LevelPayload.Cell(3, 3, 0)),
                List.of(new LevelPayload.Word(0, LevelPayload.Direction.H,
                        List.of(0, 1, 2, 3))),
                List.of("A", "B", "C", "D"), List.of("B", "C", "D", "A"), 2, 4);
        assertTrue(GameRules.canSwap(wrongLevel, wrongLevel.start(), 0, 2));
        var wrong = GameRules.applySwap(wrongLevel.start(), 0, 2);
        assertEquals(0, BattleRules.score(wrongLevel, wrongLevel.start(), wrong,
                0, SETTINGS).points());
        assertFalse(GameRules.canSwap(LEVEL, after, 0, 1));
        assertEquals(-1, BattleRules.winner(List.of(4, 4)));
    }
}
