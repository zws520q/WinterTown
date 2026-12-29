package town.winter.combatfx.server.scaling;

import java.util.Arrays;

final class DamageRules {
    enum Mode { OFF, TRANSITION, ROLLING }
    enum PhaseStatus { PENDING, ACTIVE, COMPLETE, UNAVAILABLE }
    record Phase(double threshold, boolean strict, PhaseStatus status) {}
    record Settings(Mode mode, int ticks, double budget, double overflow) {}
    record Decision(float damage, boolean opens, boolean expired) {}

    private static final int LOOKBACK = 20;
    private final long[] ticks = new long[LOOKBACK];
    private final double[] fractions = new double[LOOKBACK];
    private boolean used;
    private long until = Long.MIN_VALUE;

    DamageRules() { Arrays.fill(ticks, Long.MIN_VALUE); }

    static Settings select(Mode selected, boolean reviewed, boolean hasPhase,
                           int ticks, double budget, double overflow) {
        Mode mode = reviewed ? selected : Mode.OFF;
        if ((mode == Mode.TRANSITION) != hasPhase && mode != Mode.OFF) mode = Mode.OFF;
        return new Settings(mode, Math.max(1, Math.min(20, ticks)), budget, overflow);
    }

    Decision decide(Settings settings, Phase phase, long tick, int peak, boolean ordinary,
                    float amount, float health, double maximum) {
        if (!ordinary || peak < 2 || !HealthScale.valid(amount) || !HealthScale.valid(health)
                || !HealthScale.valid(maximum)) return new Decision(amount, false, false);
        if (settings.mode() == Mode.ROLLING) {
            double available = maximum * Math.max(0, settings.budget() - recent(tick));
            double full = Math.min(amount, available);
            return new Decision((float) (full + settings.overflow() * (amount - full)), false, false);
        }
        if (settings.mode() != Mode.TRANSITION || phase == null || phase.status() == PhaseStatus.UNAVAILABLE) {
            return new Decision(amount, false, false);
        }
        if (used) {
            boolean timedOut = until != Long.MIN_VALUE && tick >= until && phase.status() != PhaseStatus.COMPLETE;
            boolean guarded = tick < until && phase.status() != PhaseStatus.COMPLETE;
            return new Decision(guarded ? 0 : amount, false, timedOut);
        }
        if (phase.status() != PhaseStatus.PENDING) return new Decision(amount, false, false);
        float line = (float) (maximum * phase.threshold());
        if (phase.strict()) line = Math.nextDown(line);
        if (health <= line || health - amount > line || line <= 0) return new Decision(amount, false, false);
        return new Decision(health - line, true, false);
    }

    void acknowledgeWindow(Settings settings, Phase phase, Decision decision, long tick, float remaining, double maximum) {
        if ((phase != null && phase.status() == PhaseStatus.COMPLETE) || decision.expired()) until = Long.MIN_VALUE;
        if (!decision.opens() || phase == null) return;
        float line = (float) (maximum * phase.threshold());
        if (phase.strict() ? remaining < line : remaining <= line) {
            used = true;
            until = tick + settings.ticks();
        }
    }

    void record(long tick, float lost, double maximum) {
        if (!HealthScale.valid(lost) || !HealthScale.valid(maximum)) return;
        int index = Math.floorMod(tick, LOOKBACK);
        if (ticks[index] != tick) {
            ticks[index] = tick;
            fractions[index] = 0;
        }
        fractions[index] += lost / maximum;
    }

    double recent(long tick) {
        double sum = 0;
        for (int index = 0; index < LOOKBACK; index++) {
            if (ticks[index] <= tick && ticks[index] > tick - LOOKBACK) sum += fractions[index];
        }
        return sum;
    }

    boolean phaseUsed() { return used; }
    long protectionUntil() { return until; }
    void restoreWindow(boolean used, long until, long now) {
        this.used = used;
        this.until = until > now && until - now <= LOOKBACK ? until : Long.MIN_VALUE;
    }
}
