package com.bundle.orbit.battle;

import java.util.Locale;
import java.util.regex.Pattern;

/** Rejects visible-board metadata and direct answers; editorial review remains required. */
final class BattleClueQuality {
    private static final Locale TURKISH = Locale.forLanguageTag("tr-TR");
    private static final Pattern MECHANICAL = Pattern.compile(
            "(?iu).*?(?:\\d+\\s*harfli|ilk harfi|son harfi|harfle başlar).*?");

    private BattleClueQuality() { }

    static boolean useful(String clue, String answer) {
        if (clue == null || answer == null || clue.isBlank()) return false;
        String normalized = clue.toUpperCase(TURKISH);
        return !MECHANICAL.matcher(clue).matches()
                && !Pattern.compile("(?U)(?<!\\p{L})" + Pattern.quote(answer)
                        + "(?!\\p{L})").matcher(normalized).find();
    }
}
