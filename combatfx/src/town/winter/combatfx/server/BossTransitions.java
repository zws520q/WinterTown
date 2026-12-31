package town.winter.combatfx.server;

import static town.winter.combatfx.CombatNetwork.*;

public enum BossTransitions {
    AERWHALE("StunTime", WHALE),
    MINISTRY("HasStaff", MINISTER),
    ENDER_GUARDIAN("is_Helmetless", GUARDIAN),
    HYDRA_HEADS("NumHeads", HYDRA);

    public final String stateKey;
    private final int signal;

    BossTransitions(String stateKey, int signal) {
        this.stateKey = stateKey;
        this.signal = signal;
    }

    public int transition(int before, int after) {
        return switch (this) {
            case AERWHALE, ENDER_GUARDIAN -> before == 0 && after > 0 ? signal : -1;
            case MINISTRY -> before > 0 && after == 0 ? signal : -1;
            case HYDRA_HEADS -> before > after && after >= 0 ? signal : -1;
        };
    }

    public int payload(int before, int after) {
        return this == HYDRA_HEADS ? before - after : 0;
    }
}
