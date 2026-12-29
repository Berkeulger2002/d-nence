package com.bundle.orbit.battle;

import java.time.Instant;
import java.util.HashSet;
import org.springframework.core.io.support.PathMatchingResourcePatternResolver;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.mongodb.core.query.Query;
import tools.jackson.databind.ObjectMapper;

/** Test fixtures only; production Battle levels are read from MongoDB. */
final class BattleTestPool {
    private BattleTestPool() { }

    static void seed(MongoTemplate mongo, ObjectMapper json) throws Exception {
        if (mongo.count(new Query(), BattlePublishedLevel.class) > 0) return;
        var resources = new PathMatchingResourcePatternResolver()
                .getResources("classpath*:battle/pool/*.json");
        var seen = new HashSet<String>();
        for (var resource : resources) {
            try (var input = resource.getInputStream()) {
                var entry = json.readValue(input, BattleLevel.PoolEntry.class);
                if (!seen.add(entry.puzzleHash())) continue;
                mongo.insert(new BattlePublishedLevel(entry.puzzleHash(),
                        entry.shapeHash(), entry.puzzleHash(), entry.level(),
                        entry.clues(), Instant.now()));
            }
        }
    }
}
