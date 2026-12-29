package town.winter.combatfx.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;
import town.winter.combatfx.client.ClientEffects;

@Pseudo
@Mixin(targets = "net.blay09.mods.hardcorerevival.client.HardcoreRevivalClient", remap = false)
abstract class RevivalOverlayMixin {
    @Shadow private static float targetProgress;

    @Redirect(method = "onGuiDrawPost", at = @At(value = "FIELD",
            target = "Lnet/blay09/mods/hardcorerevival/client/HardcoreRevivalClient;targetProgress:F",
            ordinal = 0), require = 0, allow = 1)
    private static float combatfx$suppressWhenReplacing() {
        return ClientEffects.replacesNativeRescue() ? 0 : targetProgress;
    }
}
