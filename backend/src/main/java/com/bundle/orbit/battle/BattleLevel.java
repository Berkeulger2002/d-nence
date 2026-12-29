package com.bundle.orbit.battle;

import java.util.List;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.stereotype.Component;

/** The playable Battle pool lives in MongoDB. */
@Component
@ConditionalOnProperty(name = "orbit.battle.enabled", havingValue = "true")
public class BattleLevel {
    private final MongoTemplate mongo;

    public BattleLevel(MongoTemplate mongo) {
        this.mongo = mongo;
    }

    public List<PoolEntry> all() {
        return mongo.findAll(BattlePublishedLevel.class).stream()
                .filter(item -> item.level() != null && item.level().words() != null
                        && item.level().words().size() == 7)
                .map(item -> new PoolEntry(item.puzzleHash(), item.shapeHash(),
                        item.level(), item.clues()))
                .toList();
    }

    public record PoolEntry(String puzzleHash, String shapeHash,
                            com.bundle.orbit.level.LevelPayload level,
                            List<String> clues) { }
}
