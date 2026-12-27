package town.winter.orders;

/** One successful handover per player, including across restarts and clock rollbacks. */
final class GiftRules {
    static final long UNSENT = -1;
    static final String AMETHYST_SHARD = "minecraft:amethyst_shard";
    static final String LILAC = "minecraft:lilac";
    static final String COOKIE = "minecraft:cookie";

    static long lastDay(String saved) {
        if (saved == null || saved.isEmpty()) return UNSENT;
        try {
            long value = Long.parseLong(saved);
            if (value >= 0) return value;
        } catch (NumberFormatException ignored) {
            // Leave an unreadable claim intact. Never charge the player in that case.
        }
        return Long.MAX_VALUE;
    }

    static int pointsFor(String item) {
        return switch (item) {
            case AMETHYST_SHARD, LILAC -> 2;
            case COOKIE -> 1;
            default -> 0;
        };
    }

    static boolean available(long lastDay, long today) {
        return lastDay >= UNSENT && today > lastDay;
    }

    private GiftRules() {}
}
