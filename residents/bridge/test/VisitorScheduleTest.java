package town.winter.orders;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.List;
import java.util.Objects;
import java.util.Set;

public final class VisitorScheduleTest {
    private static int passed;

    public static void main(String[] args) {
        run("train: 9-day cycle and generic counts", VisitorScheduleTest::trainCycles);
        run("train: invalid, before first day, extreme longs", VisitorScheduleTest::trainBoundaries);
        run("arriving: fixed 9 trains x 4 over two cycles", VisitorScheduleTest::nineByFourCycle);
        run("arriving: filters residents and suppresses duplicates", VisitorScheduleTest::filtersAndDeduplicates);
        run("arriving: skips empty trains with compacted cycle", VisitorScheduleTest::compactsActiveTrains);
        run("arriving: all resident, all empty, missing inputs", VisitorScheduleTest::emptyAndMissingInputs);
        run("arriving: skipped days, rollback, order independence", VisitorScheduleTest::jumpRollbackRestart);
        run("arriving: frozen day roster on mid-day invitation", VisitorScheduleTest::frozenDayRoster);
        run("advance: no skipped service after a full train moves in", VisitorScheduleTest::advanceAfterFullTrain);
        System.out.println("OK: " + passed + " test groups passed");
    }

    private static void run(String name, Runnable test) {
        try {
            test.run();
            passed++;
            System.out.println("PASS " + name);
        } catch (RuntimeException | Error e) {
            System.err.println("FAIL " + name + ": " + e);
            e.printStackTrace();
            throw e;
        }
    }

    private static void trainCycles() {
        long first = 100L;
        assertEquals(0L, VisitorSchedule.train(first, first, 9));
        assertEquals(1L, VisitorSchedule.train(first + 1, first, 9));
        assertEquals(8L, VisitorSchedule.train(first + 8, first, 9));
        assertEquals(0L, VisitorSchedule.train(first + 9, first, 9));
        assertEquals(4L, VisitorSchedule.train(first + 22, first, 9));
        for (int i = 0; i < 20; i++) {
            assertEquals(i % 9, VisitorSchedule.train(first + i, first, 9));
        }

        // Generic train counts: nothing assumes nine trains.
        assertEquals(0L, VisitorSchedule.train(first, first, 1));
        assertEquals(0L, VisitorSchedule.train(first + 7, first, 1));
        assertEquals(2L, VisitorSchedule.train(first + 5, first, 3));
        assertEquals(1L, VisitorSchedule.train(first + 4, first, 3));

        // Negative firstDay still follows elapsed game days.
        long negativeFirst = -3L;
        assertEquals(0L, VisitorSchedule.train(-3L, negativeFirst, 9));
        assertEquals(8L, VisitorSchedule.train(5L, negativeFirst, 9));
        assertEquals(0L, VisitorSchedule.train(6L, negativeFirst, 9));
    }

    private static void trainBoundaries() {
        long first = 100L;
        assertEquals(-1L, VisitorSchedule.train(first, first, 0));
        assertEquals(-1L, VisitorSchedule.train(first + 3, first, -1));
        assertEquals(-1L, VisitorSchedule.train(first - 1, first, 9));
        assertEquals(-1L, VisitorSchedule.train(-50L, first, 9));
        assertEquals(-1L, VisitorSchedule.train(0L, 1L, 1));

        // Elapsed span is 2^64 - 1: 6 mod 9 and 1 mod 7; subtraction would overflow.
        assertEquals(6L, VisitorSchedule.train(Long.MAX_VALUE, Long.MIN_VALUE, 9));
        assertEquals(1L, VisitorSchedule.train(Long.MAX_VALUE, Long.MIN_VALUE, 7));
        assertEquals(0L, VisitorSchedule.train(Long.MIN_VALUE, Long.MIN_VALUE, 9));
    }

    private static void nineByFourCycle() {
        long first = -100L;
        List<List<String>> trains = nineByFour();
        assertEquals(9L, trains.size());
        Set<String> nobody = set();

        for (int i = 0; i < 18; i++) {
            List<String> got = VisitorSchedule.arriving(first + i, first, trains, nobody);
            assertEquals(trains.get(i % 9), got);
            assertEquals(4L, got.size());
            assertEquals(4L, new HashSet<>(got).size());
        }
        assertEquals(trains.get(0), VisitorSchedule.arriving(first, first, trains, null));
        assertEquals(trains.get(0), VisitorSchedule.arriving(first + 90, first, trains, nobody));
    }

    private static void filtersAndDeduplicates() {
        long first = 50L;
        List<List<String>> trains = list(
                list("Ada", "Bram", "Cody", "Dana"),
                list("Eli", "Fay", "Gus", "Hana"),
                list("Ivo", "Jun")
        );
        Set<String> residents = set("Bram", "Dana", "Zed");

        // Partial train: only the non-residents arrive; train index does not shift.
        assertEquals(list("Ada", "Cody"), VisitorSchedule.arriving(first, first, trains, residents));
        assertEquals(list("Eli", "Fay", "Gus", "Hana"),
                VisitorSchedule.arriving(first + 1, first, trains, residents));
        assertEquals(list("Ivo", "Jun"),
                VisitorSchedule.arriving(first + 2, first, trains, residents));
        assertEquals(3L, residents.size());
        assertTrue(!residents.contains("Ada"));

        // Duplicate/null/blank entries are cleaned up; null in residents is harmless.
        List<List<String>> messy = list(
                list("Ada", "Ada", null, "", "   ", "Bram"),
                list("Cody", null, "Cody")
        );
        Set<String> housed = set("Bram", "Ghost", (String) null);
        assertEquals(list("Ada"), VisitorSchedule.arriving(0L, 0L, messy, housed));
        assertEquals(list("Cody"), VisitorSchedule.arriving(1L, 0L, messy, housed));
    }

    private static void compactsActiveTrains() {
        long first = 10L;
        List<List<String>> trains = list(
                list("a1", "a2"),
                list("b1", "b2"),
                list("c1", "c2")
        );
        Set<String> residents = set("b1", "b2"); // middle train is fully housed

        // Compacted active cycle is [T0, T2].
        assertEquals(list("a1", "a2"), VisitorSchedule.arriving(first, first, trains, residents));
        assertEquals(list("c1", "c2"), VisitorSchedule.arriving(first + 1, first, trains, residents));
        assertEquals(list("a1", "a2"), VisitorSchedule.arriving(first + 2, first, trains, residents));
        assertEquals(list("c1", "c2"), VisitorSchedule.arriving(first + 3, first, trains, residents));

        // Only one active train remains: it is selected every day (repetition unavoidable).
        residents.addAll(list("a1", "a2"));
        assertEquals(list("c1", "c2"), VisitorSchedule.arriving(first, first, trains, residents));
        assertEquals(list("c1", "c2"), VisitorSchedule.arriving(first + 37, first, trains, residents));
        assertEquals(list("c1", "c2"), VisitorSchedule.arriving(first + 38, first, trains, residents));
    }

    private static void emptyAndMissingInputs() {
        long first = 7L;
        List<List<String>> trains = nineByFour();
        Set<String> everyone = allNames(trains);

        for (long day : new long[] {first, first + 1, first + 8, first + 100, first + 1000}) {
            assertEquals(new ArrayList<>(), VisitorSchedule.arriving(day, first, trains, everyone));
        }
        assertEquals(new ArrayList<>(), VisitorSchedule.arriving(first, first, null, null));
        assertEquals(new ArrayList<>(), VisitorSchedule.arriving(first, first, new ArrayList<>(), everyone));
        assertEquals(new ArrayList<>(), VisitorSchedule.arriving(first - 1, first, trains, set()));

        // Train slots that are null, physically empty, or only null/blank are inactive.
        List<List<String>> dead = new ArrayList<>();
        dead.add(null);
        dead.add(new ArrayList<>());
        dead.add(list((String) null, "", "   "));
        assertEquals(new ArrayList<>(), VisitorSchedule.arriving(first, first, dead, null));
        assertEquals(new ArrayList<>(), VisitorSchedule.arriving(first + 5, first, dead, set()));

        // A sole live train among dead slots still arrives without index errors.
        dead.add(1, list("Only"));
        assertEquals(list("Only"), VisitorSchedule.arriving(first, first, dead, null));
        assertEquals(list("Only"), VisitorSchedule.arriving(first + 4, first, dead, null));
    }

    private static void jumpRollbackRestart() {
        long first = 1_000L;
        List<List<String>> trains = nineByFour();
        Set<String> nobody = set();

        // Skipping ahead maps directly from calendar days: 1000 mod 9 == 1.
        long jumped = first + 1000L;
        List<String> expectedJump = trains.get(1);
        assertEquals(expectedJump, VisitorSchedule.arriving(jumped, first, trains, nobody));
        assertEquals(expectedJump, VisitorSchedule.arriving(jumped, first, trains, nobody));

        // Rolling the clock back reproduces the earlier day's roster.
        List<String> day5 = VisitorSchedule.arriving(first + 4, first, trains, nobody);
        assertEquals(trains.get(4), day5);
        assertEquals(expectedJump, VisitorSchedule.arriving(jumped, first, trains, nobody));
        assertEquals(expectedJump, VisitorSchedule.arriving(jumped, first, trains, null));

        // Rolling back before firstDay means no service yet.
        assertEquals(new ArrayList<>(), VisitorSchedule.arriving(first - 1, first, trains, nobody));
        assertEquals(-1L, VisitorSchedule.train(first - 1, first, 9));

        // Compacted active count is 7 (T0 and T3 fully housed): 23 mod 7 == 2 -> T4.
        Set<String> residents = set();
        residents.addAll(trains.get(0));
        residents.addAll(trains.get(3));
        long jumpedCompacted = first + 23L;
        assertEquals(trains.get(4), VisitorSchedule.arriving(jumpedCompacted, first, trains, residents));

        // Out-of-order queries are independent: no hidden clock, cache, or seed.
        List<String> compactedDay5 = VisitorSchedule.arriving(first + 5, first, trains, residents);
        assertEquals(trains.get(7), compactedDay5); // 5 mod 7 == 5, active[5] == T7
        assertEquals(trains.get(4), VisitorSchedule.arriving(jumpedCompacted, first, trains, residents));
        assertEquals(compactedDay5, VisitorSchedule.arriving(first + 5, first, trains, residents));
    }

    private static void frozenDayRoster() {
        long first = 200L;
        List<List<String>> trains = list(
                list("Ada", "Bram"),
                list("Cody", "Dana"),
                list("Eli", "Fay"),
                list("Gus", "Hana")
        );
        Set<String> residents = set();
        long day = first + 1L; // T1: Cody, Dana
        Set<String> dayStartSnapshot = new HashSet<>(residents);
        List<String> today = VisitorSchedule.arriving(day, first, trains, dayStartSnapshot);
        assertEquals(list("Cody", "Dana"), today);

        // Invite both of today's visitors, then keep using the frozen day-start snapshot.
        residents.addAll(today);
        assertEquals(today, VisitorSchedule.arriving(day, first, trains, dayStartSnapshot));
        assertEquals(today, VisitorSchedule.arriving(day, first, trains, new HashSet<>(dayStartSnapshot)));

        // Next rollover sees T1 gone: active [T0, T2, T3], elapsed 2 -> T3.
        Set<String> nextDaySnapshot = new HashSet<>(residents);
        assertEquals(list("Gus", "Hana"),
                VisitorSchedule.arriving(day + 1L, first, trains, nextDaySnapshot));

        // Over later days no resident is ever emitted and each day's list is duplicate-free.
        for (int step = 1; step <= 12; step++) {
            List<String> arriving = VisitorSchedule.arriving(day + step, first, trains, nextDaySnapshot);
            assertEquals(arriving.size(), new HashSet<>(arriving).size());
            for (String name : arriving) {
                assertTrue(!residents.contains(name), "resident returned as passenger: " + name);
            }
        }
    }

    private static void advanceAfterFullTrain() {
        var trains = nineByFour();
        var moved = new HashSet<>(trains.get(0));
        assertEquals(trains.get(1), VisitorSchedule.advance(1, 0, 0, trains.get(0), trains, moved));
        assertEquals(trains.get(1), VisitorSchedule.advance(9, 0, 0, trains.get(0), trains, moved));
        assertEquals(trains.get(1), VisitorSchedule.advance(9, 0, 8, trains.get(8), trains, moved));
        var previous = trains.get(0);
        for (int i = 1; i < 9; i++) {
            var today = VisitorSchedule.advance(i, 0, i - 1, previous, trains, moved);
            assertEquals(trains.get(i), today);
            moved.addAll(today);
            previous = today;
        }
        assertEquals(List.of(), VisitorSchedule.advance(9, 0, 8, previous, trains, moved));
    }

    @SafeVarargs
    private static <T> List<T> list(T... values) {
        List<T> result = new ArrayList<>(values.length);
        for (T value : values) {
            result.add(value);
        }
        return result;
    }

    private static Set<String> set(String... names) {
        return new HashSet<>(Arrays.asList(names));
    }

    private static List<List<String>> nineByFour() {
        List<List<String>> result = new ArrayList<>();
        for (int t = 0; t < 9; t++) {
            List<String> passengers = new ArrayList<>();
            for (int p = 0; p < 4; p++) {
                passengers.add("T" + t + "P" + p);
            }
            result.add(passengers);
        }
        return result;
    }

    private static Set<String> allNames(List<List<String>> trains) {
        Set<String> names = new HashSet<>();
        for (List<String> train : trains) {
            names.addAll(train);
        }
        return names;
    }

    private static void assertTrue(boolean condition) {
        assertTrue(condition, "assertion failed");
    }

    private static void assertTrue(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    private static void assertEquals(long expected, long actual) {
        if (expected != actual) {
            throw new AssertionError("expected=" + expected + " but actual=" + actual);
        }
    }

    private static void assertEquals(Object expected, Object actual) {
        if (!Objects.equals(expected, actual)) {
            throw new AssertionError("expected=" + expected + " but actual=" + actual);
        }
    }
}
