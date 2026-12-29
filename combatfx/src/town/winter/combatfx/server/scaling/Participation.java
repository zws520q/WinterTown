package town.winter.combatfx.server.scaling;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

final class Participation {
    static final int ACTIVE_TICKS = 200;
    static final int RESET_TICKS = 600;
    static final double ENTER_SQUARED = 48 * 48;
    static final double LEAVE_SQUARED = 64 * 64;

    enum Status { ACTIVE, KNOCKED_OUT, INELIGIBLE }
    record Position(Status status, double distanceSquared) {
        boolean within(double limit) {
            return Double.isFinite(distanceSquared) && distanceSquared >= 0 && distanceSquared <= limit;
        }
    }

    @FunctionalInterface interface Lookup { Position get(UUID player); }

    private record Seat(long last, boolean frozen) {}
    private final Map<UUID, Seat> seats = new HashMap<>();
    private int peak = 1;
    private long idle;

    Participation(long now) { idle = now; }

    int peak() { return peak; }
    boolean hasCredit(UUID player) { return seats.containsKey(player) && !seats.get(player).frozen(); }

    boolean eligible(UUID player, Position current) {
        var seat = seats.get(player);
        return current != null && current.status() == Status.ACTIVE
                && current.within(seat == null ? ENTER_SQUARED : LEAVE_SQUARED);
    }

    int projected(UUID player, Position current) {
        Seat seat = seats.get(player);
        int joins = eligible(player, current) && (seat == null || seat.frozen()) ? 1 : 0;
        return Math.min(6, Math.max(peak, active() + joins));
    }

    boolean credit(UUID player, Position current, long now) {
        if (!eligible(player, current)) return false;
        seats.put(player, new Seat(now, false));
        idle = now;
        peak = Math.max(peak, Math.min(6, active()));
        return true;
    }

    boolean frozen(UUID player) {
        return seats.containsKey(player) && seats.get(player).frozen();
    }

    boolean restoreFromRescue(UUID player, Position position, long now) {
        return frozen(player) && credit(player, position, now);
    }

    void prune(Lookup lookup, long now) {
        seats.entrySet().removeIf(entry -> {
            Position current = lookup.get(entry.getKey());
            if (current == null || current.status() == Status.INELIGIBLE || !current.within(LEAVE_SQUARED)) return true;
            Seat seat = entry.getValue();
            if (current.status() == Status.KNOCKED_OUT) {
                if (!seat.frozen()) entry.setValue(new Seat(seat.last(), true));
                return false;
            }
            if (seat.frozen()) return false; // Only the observed rescue or a new contribution reactivates the seat.
            return now - seat.last() >= ACTIVE_TICKS;
        });
    }

    void holdReset(long now) { idle = now; }

    boolean canReset(long now, boolean atHome, boolean hasTarget, boolean forcedTransition) {
        if (!atHome || hasTarget || forcedTransition || seats.values().stream().anyMatch(Seat::frozen)) holdReset(now);
        return atHome && now - idle >= RESET_TICKS;
    }

    int active() {
        return (int) seats.values().stream().filter(seat -> !seat.frozen()).count();
    }

    void forEachActive(java.util.function.Consumer<UUID> action) {
        seats.forEach((id, seat) -> { if (!seat.frozen()) action.accept(id); });
    }

    void restorePeak(int value) { peak = Math.max(1, Math.min(6, value)); }
}
