package town.winter.combatfx.server.scaling;

import java.util.Map;

final class BossProfiles {
    enum Readiness { OBSERVE, VERIFIED }

    record Profile(String owner, String version, Readiness readiness, boolean phase) {
        boolean writesAllowed() { return readiness == Readiness.VERIFIED; }
    }

    private static final Map<String, Profile> PROFILES = Map.of(
            "twilightforest:minoshroom", new Profile("twilightforest", "4.3.2508", Readiness.VERIFIED, false),
            "undergarden:forgotten_guardian", new Profile("undergarden", "0.8.14", Readiness.VERIFIED, false));

    private BossProfiles() {}

    static Profile find(String entity) { return PROFILES.get(entity); }
    static long verifiedCount() { return PROFILES.values().stream().filter(Profile::writesAllowed).count(); }
}
