package town.winter.orders;

import java.util.UUID;

/** Portable per-player daily order core; pure Java, no game or IO dependencies. */
public final class DailyRoll {
    private static final long GOLDEN = 0x9E3779B97F4A7C15L;
    private static final String SEP = "|";

    private DailyRoll() {
    }

    public static long day(long overworldDayTime) {
        return Math.floorDiv(overworldDayTime, 24000L);
    }

    public static int index(long seed, UUID player, String role, long day, int size) {
        if (size < 2) {
            return 0;
        }
        if (size == 2) {
            // Two slots must alternate globally; only the starting orientation is keyed.
            return (int) (Math.floorMod(day, 2L) ^ (key(seed, player, role, 0L) & 1L));
        }
        long cycle = Math.floorDiv(day, (long) size);
        int slot = (int) Math.floorMod(day, (long) size);
        int[] order = order(seed, player, role, cycle, size);
        int[] prev = order(seed, player, role, cycle - 1, size);
        if (order[0] == prev[size - 1]) {
            int swap = order[0];
            order[0] = order[1];
            order[1] = swap;
        }
        return order[slot];
    }

    public static int progress(String saved, long day, String item, int goal) {
        if (saved == null || saved.isEmpty() || item == null || goal <= 0) {
            return 0;
        }
        int first = saved.indexOf(SEP);
        int second = first < 0 ? -1 : saved.indexOf(SEP, first + 1);
        if (first <= 0 || second <= first + 1) {
            return 0;
        }
        try {
            long savedDay = Long.parseLong(saved.substring(0, first));
            int value = Integer.parseInt(saved.substring(first + 1, second));
            if (savedDay != day || value < 0 || !item.equals(saved.substring(second + 1))) {
                return 0;
            }
            return Math.min(value, goal);
        } catch (NumberFormatException malformed) {
            return 0;
        }
    }

    public static String save(long day, String item, int value) {
        return day + SEP + Math.max(0, value) + SEP + (item == null ? "" : item);
    }

    public static int accepted(int goal, int progress, int offered) {
        if (goal <= 0 || offered <= 0) {
            return 0;
        }
        int have = Math.max(0, Math.min(goal, progress));
        return Math.min(goal - have, offered);
    }

    private static int[] order(long seed, UUID player, String role, long cycle, int size) {
        int[] pool = new int[size];
        for (int i = 0; i < size; i++) {
            pool[i] = i;
        }
        long state = key(seed, player, role, cycle);
        for (int i = size - 1; i > 0; i--) {
            state = mix(state + GOLDEN);
            int j = (int) Math.floorMod(state, (long) (i + 1));
            int swap = pool[i];
            pool[i] = pool[j];
            pool[j] = swap;
        }
        return pool;
    }

    private static long key(long seed, UUID player, String role, long cycle) {
        long state = mix(seed ^ GOLDEN);
        long hi = player == null ? 0L : player.getMostSignificantBits();
        long lo = player == null ? 0L : player.getLeastSignificantBits();
        state = mix(mix(state ^ hi) ^ lo);
        long roleHash = 0xCBF29CE484222325L;
        if (role != null) {
            for (int i = 0; i < role.length(); i++) {
                roleHash = mix(roleHash ^ role.charAt(i));
            }
        }
        return mix(mix(state ^ roleHash) ^ cycle);
    }

    private static long mix(long z) {
        z = (z ^ (z >>> 30)) * 0xBF58476D1CE4E5B9L;
        z = (z ^ (z >>> 27)) * 0x94D049BB133111EBL;
        return z ^ (z >>> 31);
    }
}
