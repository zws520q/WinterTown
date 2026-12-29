package town.winter.combatfx.dodge;

/** Server tick ledger. The interval ending at the input tick is settled first. */
public final class DodgeState {
    public static final int ACTION = 6;
    public static final int INTERVAL = 8;
    public static final int BUFFER = 4;
    public static final int COYOTE = 2;
    public static final int FOLLOW_UP = 2;
    public static final int MAX_CHARGES = 7;
    private static final long NEVER = Long.MIN_VALUE / 2;

    private int charges;
    private int limit;
    private int progress;
    private int recharge;
    private long tick;
    private long started = NEVER;
    private long ready;
    private boolean tail;

    public DodgeState(long tick, int limit, int recharge) {
        this(tick, limit, recharge, limit, 0, 0);
    }

    public DodgeState(long tick, int limit, int recharge, int charges, int progress, int wait) {
        this.tick = tick;
        this.limit = limit;
        this.recharge = recharge;
        this.charges = Math.max(0, Math.min(limit, charges));
        this.progress = this.charges == limit ? 0 : Math.max(0, Math.min(recharge - 1, progress));
        this.ready = tick + Math.max(0, Math.min(INTERVAL, wait));
    }

    public void advance(long now) {
        if (now <= tick) return;
        long idle = now - Math.max(tick, Math.min(now, started + ACTION));
        long total = idle + progress;
        charges += (int) Math.min(limit - charges, total / recharge);
        progress = charges == limit ? 0 : (int) (total % recharge);
        tick = now;
    }

    public void attributes(int newLimit, int newRecharge) {
        if (newRecharge != recharge) progress = progress * newRecharge / recharge;
        recharge = newRecharge;
        limit = newLimit;
        charges = Math.min(charges, limit);
        if (charges == limit) progress = 0;
    }

    public boolean canStart() { return charges > 0 && remaining() == 0; }

    public boolean start() {
        if (!canStart()) return false;
        --charges;
        started = tick;
        ready = tick + INTERVAL;
        tail = true;
        return true;
    }

    public void cancelAction() { started = NEVER; tail = false; }
    public void releaseTail() { tail = false; }
    public boolean acting() { return actionRemaining() > 0; }
    public boolean followUpOpen() { return acting() && actionRemaining() <= FOLLOW_UP; }
    public boolean guarded() { return acting() || tail && tick == started + ACTION; }
    public int remaining() { return (int) Math.max(0, ready - tick); }
    public int actionRemaining() { return (int) Math.max(0, started + ACTION - tick); }
    public int charges() { return charges; }
    public int limit() { return limit; }
    public int progress() { return progress; }
    public int recharge() { return recharge; }

    public static boolean inputExpired(long pressed, long now) { return now - pressed > BUFFER; }
}
