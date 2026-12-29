package town.winter.combatfx.client;

import net.minecraftforge.common.ForgeConfigSpec;

public final class ClientOptions {
    public enum Shake {
        OFF(0), HALF(.5), FULL(1);
        final double scale;
        Shake(double scale) { this.scale = scale; }
    }

    public static final ForgeConfigSpec SPEC;
    static final ForgeConfigSpec.EnumValue<Shake> SHAKE;
    static final ForgeConfigSpec.BooleanValue PROMPTS;
    static final ForgeConfigSpec.BooleanValue RESCUE;

    static {
        var builder = new ForgeConfigSpec.Builder();
        SHAKE = builder.comment("Camera shake: OFF, HALF, FULL.").defineEnum("shake", Shake.HALF);
        PROMPTS = builder.comment("Show combat prompts.").define("prompts", true);
        RESCUE = builder.comment("Use the CombatFX rescue progress bar.").define("rescueHud", true);
        SPEC = builder.build();
    }

    private ClientOptions() {}
}
