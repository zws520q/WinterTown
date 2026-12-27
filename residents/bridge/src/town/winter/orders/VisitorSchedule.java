package town.winter.orders;

import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/**
 * Pure, stateless visitor-train schedule.
 *
 * <p>{@code firstDay} is the first service day; afterwards one train arrives every
 * game day. Train indices are zero-based. Every result depends only on the arguments,
 * so clock rollback, skipped days and JVM restarts reproduce the same schedule.
 *
 * <p>To keep a day's roster stable while visitors are being invited, the caller freezes
 * the day's resident snapshot (or the returned roster) at day rollover and does not
 * recompute today's train against a live resident set during the same day.
 */
public final class VisitorSchedule {
    private VisitorSchedule() {
    }

    /**
     * Returns the zero-based train index serving {@code day}.
     *
     * @return an index in {@code [0, trains)}, or {@code -1} when no train runs
     *         ({@code trains <= 0} or {@code day < firstDay})
     */
    public static int train(long day, long firstDay, int trains) {
        if (trains <= 0 || day < firstDay) {
            return -1;
        }
        return cycleOffset(day, firstDay, trains);
    }

    /** Start with the train following the last actual arrival. Indexing the new compact
     * list from the original date would skip a train when yesterday's last rider moved in. */
    public static List<String> advance(long day, long firstDay, long lastDay, List<String> last,
                                       List<List<String>> trains, Set<String> residents) {
        if (day > lastDay && !last.isEmpty()) {
            for (int i = 0; i < trains.size(); i++) {
                if (trains.get(i).contains(last.get(0))) {
                    var next = new ArrayList<>(trains);
                    Collections.rotate(next, -i - 1);
                    return arriving(day, lastDay + 1, next, residents);
                }
            }
        }
        return arriving(day, firstDay, trains, residents);
    }

    /**
     * Returns the fresh list of unique, non-resident passengers arriving on {@code day},
     * preserving their order in the selected train.
     *
     * <p>Trains with no remaining passengers are removed before indexing; the remaining
     * trains form a compact cycle indexed by elapsed game days. A null/empty train list,
     * a day before {@code firstDay}, or a roster in which everybody has moved in yields
     * an empty list. A null {@code residents} set means nobody has moved in yet. Null or
     * blank passenger names are ignored, and duplicate names are emitted at most once.
     */
    public static List<String> arriving(long day, long firstDay,
                                        List<List<String>> trains, Set<String> residents) {
        List<String> empty = new ArrayList<>();
        if (day < firstDay || trains == null || trains.isEmpty()) {
            return empty;
        }

        Set<String> housed = residents == null ? Set.of() : residents;
        List<List<String>> active = new ArrayList<>();
        for (List<String> train : trains) {
            List<String> passengers = passengers(train, housed);
            if (!passengers.isEmpty()) {
                active.add(passengers);
            }
        }
        if (active.isEmpty()) {
            return empty;
        }

        int index = cycleOffset(day, firstDay, active.size());
        return new ArrayList<>(active.get(index));
    }

    private static List<String> passengers(List<String> train, Set<String> residents) {
        List<String> result = new ArrayList<>();
        if (train == null || train.isEmpty()) {
            return result;
        }
        Set<String> seen = new HashSet<>();
        for (String name : train) {
            if (name != null && !name.isBlank() && !residents.contains(name) && seen.add(name)) {
                result.add(name);
            }
        }
        return result;
    }

    /**
     * Computes {@code (day - firstDay) mod cycle} without overflowing on extreme longs.
     * Callers must pass {@code cycle > 0}.
     */
    private static int cycleOffset(long day, long firstDay, int cycle) {
        long length = cycle;
        long days = Math.floorMod(day, length) - Math.floorMod(firstDay, length);
        return (int) Math.floorMod(days, length);
    }
}
