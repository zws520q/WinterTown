package town.winter.combatfx.server;

import static town.winter.combatfx.CombatNetwork.*;

public enum BossTransitions {
    LICH("ShadowClone", "ShieldStrength", LICH_BREAK),
    WARMONGER(null, "Is_Shield_Break", IGNIS),
    AERWHALE(null, "StunTime", WHALE),
    MINISTRY(null, "HasStaff", MINISTER),
    ENDER_GUARDIAN(null, "is_Helmetless", GUARDIAN),
    HYDRA_HEADS(null, "NumHeads", HYDRA);

    public final String exclusionKey;
    public final String stateKey;
    private final int signal;

    BossTransitions(String exclusionKey, String stateKey, int signal) {
        this.exclusionKey = exclusionKey;
        this.stateKey = stateKey;
        this.signal = signal;
    }

    public int transition(int before, int after) {
        return switch (this) {
            case LICH -> before > after && after >= 0 ? (after == 0 ? signal : LICH_CHIP) : -1;
            case WARMONGER, AERWHALE, ENDER_GUARDIAN -> before == 0 && after > 0 ? signal : -1;
            case MINISTRY -> before > 0 && after == 0 ? signal : -1;
            case HYDRA_HEADS -> before > after && after >= 0 ? signal : -1;
        };
    }

    public static boolean ignisBlastFrame(int previous, int current) {
        return previous >= 0 && previous < 25 && current >= 25;
    }

    public int payload(int before, int after) {
        return this == LICH ? after : this == HYDRA_HEADS ? before - after : 0;
    }
}
