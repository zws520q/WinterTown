package town.winter.orders;

import java.util.Arrays;
import java.util.UUID;

public final class DailyRollTest {
    private static final UUID PLAYER_A = UUID.fromString("00000000-0000-0000-0000-000000000001");
    private static final UUID PLAYER_B = UUID.fromString("00000000-0000-0000-0000-000000000002");
    private static final UUID PLAYER_C = UUID.fromString("11111111-2222-3333-4444-555555555555");
    private static int checks;

    public static void main(String[] args) {
        testDay();
        testIndex();
        testMultiPlayerAndSeed();
        testSaveAndProgress();
        testAccepted();
        testDailyClaimFlow();
        System.out.println("OK: " + checks + " checks passed");
    }

    private static void testDay() {
        eq(0L, DailyRoll.day(0L), "day 0");
        eq(0L, DailyRoll.day(23999L), "last tick of day 0");
        eq(1L, DailyRoll.day(24000L), "day 1");
        eq(1L, DailyRoll.day(47999L), "last tick of day 1");
        eq(2L, DailyRoll.day(48000L), "day 2");
        eq(-1L, DailyRoll.day(-1L), "negative tick floors down");
        eq(-1L, DailyRoll.day(-24000L), "negative day -1");
        eq(-2L, DailyRoll.day(-24001L), "negative day -2");
        eq(123456L, DailyRoll.day(123456L * 24000L + 23999L), "large day");
        // Sleeping jumps the overworld clock from late day 0 to morning of day 1.
        long beforeSleep = 13000L;
        long afterSleep = 24000L;
        eq(0L, DailyRoll.day(beforeSleep), "before sleep");
        eq(1L, DailyRoll.day(afterSleep), "after sleep");
        check(DailyRoll.index(42L, PLAYER_A, "innkeeper", DailyRoll.day(beforeSleep), 7)
                != DailyRoll.index(42L, PLAYER_A, "innkeeper", DailyRoll.day(afterSleep), 7),
                "sleep changes the roll");
    }

    private static void testIndex() {
        for (int size : new int[] {2, 3, 4, 5, 6, 7, 11}) {
            for (long d = -2L * size; d <= 4L * size; d++) {
                int idx = DailyRoll.index(42L, PLAYER_A, "innkeeper", d, size);
                check(idx >= 0 && idx < size, "range size=" + size + " day=" + d);
                eq(idx, DailyRoll.index(42L, PLAYER_A, "innkeeper", d, size), "restart deterministic");
                if (d < 4L * size) {
                    check(idx != DailyRoll.index(42L, PLAYER_A, "innkeeper", d + 1, size),
                            "consecutive differs size=" + size + " day=" + d);
                }
            }
            for (long cycle = -2L; cycle <= 4L; cycle++) {
                boolean[] seen = new boolean[size];
                for (int slot = 0; slot < size; slot++) {
                    int idx = DailyRoll.index(42L, PLAYER_A, "innkeeper", cycle * size + slot, size);
                    check(!seen[idx], "cycle permutation size=" + size + " cycle=" + cycle);
                    seen[idx] = true;
                }
            }
            if (size >= 3) {
                int[] cycle0 = cycleOrder(42L, PLAYER_A, "innkeeper", 0L, size);
                boolean varied = false;
                for (long cycle = 1; cycle < 5; cycle++) {
                    varied |= !Arrays.equals(cycle0, cycleOrder(42L, PLAYER_A, "innkeeper", cycle, size));
                }
                check(varied, "cycle orders vary size=" + size);
                boolean pureRotation = false;
                for (int shift = 0; shift < size; shift++) {
                    boolean same = true;
                    for (long d = 0; d < 6L * size; d++) {
                        if (DailyRoll.index(42L, PLAYER_A, "innkeeper", d, size) != (d + shift) % size) {
                            same = false;
                            break;
                        }
                    }
                    pureRotation |= same;
                }
                check(!pureRotation, "not a fixed rotation size=" + size);
            }
        }
    }

    private static void testMultiPlayerAndSeed() {
        int size = 7;
        int[] base = cycleOrder(42L, PLAYER_A, "innkeeper", 0L, size);
        check(!Arrays.equals(base, cycleOrder(42L, PLAYER_B, "innkeeper", 0L, size)),
                "different player changes order");
        check(!Arrays.equals(base, cycleOrder(42L, PLAYER_A, "smith", 0L, size)),
                "different role changes order");
        check(!Arrays.equals(base, cycleOrder(43L, PLAYER_A, "innkeeper", 0L, size)),
                "different seed changes order");
        check(!Arrays.equals(cycleOrder(42L, PLAYER_B, "innkeeper", 0L, size),
                cycleOrder(42L, PLAYER_A, "smith", 0L, size)), "player and role both mixed");
        for (UUID player : new UUID[] {PLAYER_A, PLAYER_B, PLAYER_C}) {
            boolean[] seen = new boolean[size];
            for (int d = 0; d < size; d++) {
                int idx = DailyRoll.index(42L, player, "innkeeper", d, size);
                check(idx >= 0 && idx < size && !seen[idx], "multi-player full cycle");
                seen[idx] = true;
            }
        }
    }

    private static void testSaveAndProgress() {
        long day = 123L;
        String item = "minecraft:apple";
        String saved = DailyRoll.save(day, item, 3);
        check(saved.contains(item), "item with colon preserved");
        eq(3, DailyRoll.progress(saved, day, item, 5), "roundtrip");
        eq(3, DailyRoll.progress(saved, day, item, 3), "clamped at goal");
        eq(0, DailyRoll.progress(saved, day + 1, item, 5), "different day");
        eq(0, DailyRoll.progress(saved, day, "minecraft:bread", 5), "different item");
        eq(0, DailyRoll.progress(saved, day, item, 0), "zero goal");
        eq(0, DailyRoll.progress(saved, day, item, -5), "negative goal");
        eq(0, DailyRoll.progress(null, day, item, 5), "null saved");
        eq(0, DailyRoll.progress("", day, item, 5), "empty saved");
        for (String bad : new String[] {"garbage", "   ", "1|2", "1||apple", "|2|apple",
                "x|2|apple", "1|x|apple", "1|2|", "1|2|apple|extra",
                "999999999999999999999|2|minecraft:apple", "1|999999999999|minecraft:apple"}) {
            eq(0, DailyRoll.progress(bad, 1L, "minecraft:apple", 5), "malformed: " + bad);
        }
        eq(0, DailyRoll.progress("1|-2|minecraft:apple", 1L, "minecraft:apple", 5), "negative saved value");
        eq(5, DailyRoll.progress("1|99|minecraft:apple", 1L, "minecraft:apple", 5), "over-goal saved value");
        eq(0, DailyRoll.progress(saved, day, null, 5), "null item");
        String pipeItem = "mod:a|b:c";
        eq(4, DailyRoll.progress(DailyRoll.save(7L, pipeItem, 4), 7L, pipeItem, 9), "pipe in item");
        eq(0, DailyRoll.progress(DailyRoll.save(7L, item, -3), 7L, item, 9), "negative save normalized");
        eq(2, DailyRoll.progress(DailyRoll.save(day, item, 2), day, item, 5), "player A variable");
        eq(0, DailyRoll.progress(DailyRoll.save(day, item, 0), day, item, 5), "player B variable");
    }

    private static void testAccepted() {
        eq(3, DailyRoll.accepted(10, 0, 3), "fresh accept");
        eq(3, DailyRoll.accepted(10, 7, 5), "remaining only");
        eq(0, DailyRoll.accepted(10, 10, 5), "already full");
        eq(0, DailyRoll.accepted(10, 12, 5), "over goal");
        eq(0, DailyRoll.accepted(10, 0, 0), "zero offered");
        eq(0, DailyRoll.accepted(10, 0, -5), "negative offered");
        eq(0, DailyRoll.accepted(-1, 0, 5), "negative goal");
        eq(0, DailyRoll.accepted(0, 0, 5), "zero goal");
        eq(10, DailyRoll.accepted(10, -5, 99), "negative progress capped at goal");
        eq(3, DailyRoll.accepted(10, -5, 3), "negative progress with small offer");
        eq(0, DailyRoll.accepted(10, 3, -2), "negative offered after progress");
        eq(Integer.MAX_VALUE, DailyRoll.accepted(Integer.MAX_VALUE, 0, Integer.MAX_VALUE), "max goal and offer");
        eq(Integer.MAX_VALUE, DailyRoll.accepted(Integer.MAX_VALUE, Integer.MIN_VALUE, Integer.MAX_VALUE),
                "min progress");
        eq(0, DailyRoll.accepted(Integer.MAX_VALUE, Integer.MAX_VALUE, 1), "max goal full");
        for (int goal = -2; goal <= 8; goal++) {
            for (int have = -3; have <= 10; have++) {
                for (int offered = -3; offered <= 10; offered++) {
                    int got = DailyRoll.accepted(goal, have, offered);
                    check(got >= 0, "accepted nonnegative");
                    if (goal <= 0 || offered <= 0) {
                        check(got == 0, "accepted zero on invalid");
                    } else {
                        int clamped = Math.max(0, Math.min(goal, have));
                        check(got == Math.min(offered, goal - clamped), "accepted formula");
                    }
                }
            }
        }
    }

    private static void testDailyClaimFlow() {
        UUID player = PLAYER_A;
        String item = "minecraft:apple";
        int goal = 5;
        long day0 = DailyRoll.day(12500L);
        long day1 = DailyRoll.day(24000L); // slept through the night
        check(day0 != day1, "sleep crosses day");
        int firstIndex = DailyRoll.index(7L, player, "innkeeper", day0, 5);
        eq(firstIndex, DailyRoll.index(7L, player, "innkeeper", day0, 5), "same-day restart");
        String saved = DailyRoll.save(day0, item, 0);
        int take1 = DailyRoll.accepted(goal, DailyRoll.progress(saved, day0, item, goal), 3);
        eq(3, take1, "first claim");
        saved = DailyRoll.save(day0, item, DailyRoll.progress(saved, day0, item, goal) + take1);
        // Restart: the saved string is the only state carried forward.
        int progress = DailyRoll.progress(saved, day0, item, goal);
        eq(3, progress, "progress after restart");
        eq(2, DailyRoll.accepted(goal, progress, 4), "second claim capped");
        saved = DailyRoll.save(day0, item, progress + 2);
        eq(0, DailyRoll.accepted(goal, DailyRoll.progress(saved, day0, item, goal), 5), "no double claim");
        eq(0, DailyRoll.progress(saved, day1, item, goal), "new day resets progress");
        eq(3, DailyRoll.accepted(goal, DailyRoll.progress(saved, day1, item, goal), 3), "claim next day");
        check(firstIndex != DailyRoll.index(7L, player, "innkeeper", day1, 5), "next day different roll");
        eq(0, DailyRoll.progress(saved, day0, "minecraft:bread", goal), "other item resets progress");
    }

    private static int[] cycleOrder(long seed, UUID player, String role, long cycle, int size) {
        int[] out = new int[size];
        for (int i = 0; i < size; i++) {
            out[i] = DailyRoll.index(seed, player, role, cycle * size + i, size);
        }
        return out;
    }

    private static void check(boolean condition, String label) {
        checks++;
        if (!condition) {
            throw new AssertionError("FAILED: " + label);
        }
    }

    private static void eq(long expected, long actual, String label) {
        check(expected == actual, label + " expected=" + expected + " actual=" + actual);
    }
}
