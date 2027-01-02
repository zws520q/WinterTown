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
    static final ForgeConfigSpec.BooleanValue COMBO;
    static final ForgeConfigSpec.BooleanValue CRITICAL;
    static final ForgeConfigSpec.BooleanValue SOUNDS;
    static final ForgeConfigSpec.BooleanValue AFTERIMAGE;
    static final ForgeConfigSpec.BooleanValue SPARKS;
    static final ForgeConfigSpec.BooleanValue EDGE;
    static final ForgeConfigSpec.BooleanValue FOV;
    static final ForgeConfigSpec.BooleanValue DODGE_FOV;
    static final ForgeConfigSpec.BooleanValue REMOTE;
    static final ForgeConfigSpec.BooleanValue REDUCE_MOTION;
    static final ForgeConfigSpec.BooleanValue DODGE;
    static final ForgeConfigSpec.BooleanValue PARRY;
    static final ForgeConfigSpec.BooleanValue VICTORY;
    static final ForgeConfigSpec.BooleanValue PERIL;
    static final ForgeConfigSpec.BooleanValue STORY;
    private static final ForgeConfigSpec.BooleanValue QUEST_RECIPES;
    static final ForgeConfigSpec.DoubleValue GAIN;

    static {
        var builder = new ForgeConfigSpec.Builder();
        SHAKE = builder.comment("Camera shake: OFF, HALF, FULL.").defineEnum("shake", Shake.HALF);
        PROMPTS = builder.comment("Show combat prompts.").define("prompts", true);
        RESCUE = builder.comment("Use the CombatFX rescue progress bar.").define("rescueHud", true);
        COMBO = builder.define("combo", true);
        CRITICAL = builder.define("critical", true);
        SOUNDS = builder.define("sounds", true);
        AFTERIMAGE = builder.define("afterimage", true);
        SPARKS = builder.define("sparks", true);
        EDGE = builder.define("edge", true);
        FOV = builder.define("fovPulse", true);
        DODGE_FOV = builder.define("perfectDodgeFovPulse", false);
        REMOTE = builder.define("remoteFx", true);
        REDUCE_MOTION = builder.define("reduceMotion", false);
        DODGE = builder.define("perfectDodge", true);
        PARRY = builder.define("perfectParry", true);
        VICTORY = builder.define("victory", true);
        PERIL = builder.define("peril", true);
        STORY = builder.define("cinematicSubtitles", true);
        QUEST_RECIPES = builder.comment("Open JEI from item quests with Ctrl+left click on the map.")
                .define("questRecipeShortcuts", true);
        GAIN = builder.defineInRange("soundGain", 1.0, 0, 1);
        SPEC = builder.build();
    }

    public static boolean questRecipeShortcuts() {
        return QUEST_RECIPES.get();
    }

    private ClientOptions() {}
}
