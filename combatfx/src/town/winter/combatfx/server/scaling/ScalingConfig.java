package town.winter.combatfx.server.scaling;

import net.minecraftforge.common.ForgeConfigSpec;

public final class ScalingConfig {
    public static final ForgeConfigSpec SPEC;
    static final ForgeConfigSpec.BooleanValue OBSERVE;
    static final ForgeConfigSpec.BooleanValue SCALE;
    static final ForgeConfigSpec.BooleanValue NOTICES;
    static final ForgeConfigSpec.EnumValue<DamageRules.Mode> PROTECTION;
    static final ForgeConfigSpec.IntValue WINDOW;
    static final ForgeConfigSpec.DoubleValue BUDGET;
    static final ForgeConfigSpec.DoubleValue OVERFLOW;

    static {
        var builder = new ForgeConfigSpec.Builder();
        OBSERVE = builder.comment("Track verified contributions on the observation list.").define("observe", true);
        SCALE = builder.comment("Scale individually verified profiles; the production allowlist is currently empty.")
                .define("scaleVerifiedTargets", true);
        NOTICES = builder.comment("One fog notice per participating player per scaled fight.").define("notices", true);
        PROTECTION = builder.comment("OFF, TRANSITION or ROLLING. Applied only to compatible verified profiles.")
                .defineEnum("protection", DamageRules.Mode.OFF);
        WINDOW = builder.defineInRange("transitionTicks", 20, 1, 20);
        BUDGET = builder.defineInRange("rollingBudgetFraction", .12, .001, 1);
        OVERFLOW = builder.defineInRange("rollingOverflowFraction", .35, 0, 1);
        SPEC = builder.build();
    }

    private ScalingConfig() {}

    static DamageRules.Settings snapshot(BossProfiles.Profile profile) {
        return DamageRules.select(PROTECTION.get(), profile.writesAllowed(), profile.phase(),
                WINDOW.get(), BUDGET.get(), OVERFLOW.get());
    }
}
