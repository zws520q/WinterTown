package town.winter.combatfx.mixin;

import java.util.List;
import java.util.Set;
import net.minecraftforge.fml.loading.LoadingModList;
import org.objectweb.asm.tree.ClassNode;
import org.spongepowered.asm.mixin.extensibility.IMixinConfigPlugin;
import org.spongepowered.asm.mixin.extensibility.IMixinInfo;

public final class CombatMixinPlugin implements IMixinConfigPlugin {
    private static boolean version(String id, String expected) {
        var mods = LoadingModList.get();
        if (mods == null) return false;
        var file = mods.getModFileById(id);
        return file != null && file.getMods().stream().anyMatch(mod ->
                id.equals(mod.getModId()) && expected.equals(mod.getVersion().toString()));
    }

    @Override
    public boolean shouldApplyMixin(String target, String mixin) {
        if (mixin.contains(".client.jei."))
            return version("ftbquests", "2001.4.22") && version("ftblibrary", "2001.2.13")
                    && version("jei", "15.56.0.205");
        if (mixin.endsWith(".TownResidentStoryMixin") || mixin.endsWith(".TownParcelStoryMixin"))
            return version("wintertown_orders", "0.5.0");
        if (mixin.endsWith(".IgnisShieldMixin"))
            return version("cataclysm", "3.31") && version("lionfishapi", "3.0");
        if (mixin.endsWith(".LichShieldMixin")) return version("twilightforest", "4.3.2508");
        if (mixin.endsWith(".RehookedRollMixin")) return version("rehooked", "1.8.3-1.20.1");
        if (mixin.endsWith(".SimplySwordsRollMixin")) return version("simplyswords", "1.70.2-1.20.1");
        if (mixin.endsWith(".CombatActionMixin") || mixin.endsWith(".PlayerAttackMixin")
                || mixin.endsWith(".CueDeliveryMixin") || mixin.endsWith(".LegacyVictoryTitleMixin")) return true;
        if (mixin.endsWith(".LateMeleeMixin") || mixin.endsWith(".DodgePublishMixin")
                || mixin.endsWith(".NativeRollHudMixin") || mixin.endsWith(".RollManagerMixin"))
            return version("combatroll", "1.3.3+1.20.1");
        if (mixin.endsWith(".ScalingDamageMixin")) return true;
        if (!version("hardcorerevival", "20.1.19") || !version("balm", "7.3.44")) return false;
        return !mixin.endsWith(".LifedrainTargetMixin") || version("twilightforest", "4.3.2508");
    }

    @Override public void onLoad(String pkg) {}
    @Override public String getRefMapperConfig() { return null; }
    @Override public void acceptTargets(Set<String> own, Set<String> other) {}
    @Override public List<String> getMixins() { return null; }
    @Override public void preApply(String name, ClassNode target, String mixin, IMixinInfo info) {}
    @Override
    public void postApply(String name, ClassNode target, String mixin, IMixinInfo info) {
        if (mixin.endsWith(".LateMeleeMixin")) {
            town.winter.combatfx.dodge.DodgeServer.lateHook = target.methods.stream()
                    .anyMatch(method -> method.name.contains("combatfx$lateStrike"));
            return;
        }
        if (mixin.endsWith(".ScalingDamageMixin")) {
            boolean ready = java.util.stream.Stream.of("combatfx$accepted", "combatfx$settled", "combatfx$release")
                    .allMatch(marker -> target.methods.stream().anyMatch(method -> {
                        for (var instruction : method.instructions) {
                            if (instruction instanceof org.objectweb.asm.tree.MethodInsnNode call
                                    && call.name.contains(marker)) return true;
                        }
                        return false;
                    }));
            town.winter.combatfx.server.scaling.ScalingHookStatus.complete = ready;
            if (ready) town.winter.combatfx.CombatFx.LOG.info("CombatFX scaled damage settlement hooks attached");
            else town.winter.combatfx.CombatFx.LOG.warn("CombatFX damage settlement unavailable; scaling disabled");
            return;
        }
        if (!mixin.endsWith(".LifedrainTargetMixin")) return;
        boolean applied = target.methods.stream().anyMatch(method -> method.name.contains("combatfx$skipKnockedOut"));
        if (applied) town.winter.combatfx.CombatFx.LOG.info("CombatFX lifedrain target guard attached");
        else town.winter.combatfx.CombatFx.LOG.warn("CombatFX target guard missing; using the early attack fallback");
    }
}
