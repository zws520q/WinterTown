package town.winter.combatfx.server;

/** Tick-domain thresholds shared by the server logic and portable assertions. */
public final class CombatCueState {
    private int combo;
    private int last = Integer.MIN_VALUE / 2;
    private int vital;
    private int atLow;
    private int recovering;
    private int leavingCritical;

    public int hit(int tick) {
        if (tick == last) return combo;
        combo = tick - last <= 55 ? Math.min(combo + 1, 999) : 1;
        last = tick;
        return combo;
    }

    public static float pitch(int count) {
        int cents = count >= 8 ? 90 : count >= 5 ? 70 : count >= 3 ? 40 : count == 2 ? 20 : 0;
        return (float)Math.pow(2, cents/1200.0);
    }

    public int vital(double ratio) {
        atLow = ratio <= .25 ? Math.min(2, atLow + 1) : 0;
        recovering = ratio >= .32 ? Math.min(10, recovering + 1) : 0;
        leavingCritical = ratio > .16 ? Math.min(10, leavingCritical + 1) : 0;
        if (vital == 0 && atLow == 2) vital = ratio <= .125 ? 2 : 1;
        else if (vital != 0 && recovering == 10) vital = 0;
        else if (vital == 1 && ratio <= .125) vital = 2;
        else if (vital == 2 && leavingCritical == 10) vital = 1;
        return vital;
    }

    public void reset() { combo = vital = atLow = recovering = leavingCritical = 0; last = Integer.MIN_VALUE / 2; }
}
