package com.bundle.orbit.battle;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

class BattleClueQualityTest {
    @Test
    void rejectsBoardMetadataAndTheAnswerButAllowsMeaning() {
        assertFalse(BattleClueQuality.useful("6 harfli bir isim. İlk harfi T.", "TANKER"));
        assertFalse(BattleClueQuality.useful("Bu kelime TANKER.", "TANKER"));
        assertTrue(BattleClueQuality.useful(
                "Sıvı yükleri büyük tanklarda taşıyan gemi.", "TANKER"));
    }
}
