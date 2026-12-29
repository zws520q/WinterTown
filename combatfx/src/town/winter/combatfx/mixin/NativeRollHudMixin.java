package town.winter.combatfx.mixin;

import net.minecraftforge.client.event.RenderGuiEvent;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import town.winter.combatfx.client.DodgeClient;

@Mixin(targets = "net.combatroll.forge.client.ForgeClientEvents", remap = false)
abstract class NativeRollHudMixin {
    @Inject(method = "onRenderHud", at = @At("HEAD"), cancellable = true, require = 1)
    private static void combatfx$rollHud(RenderGuiEvent.Post event, CallbackInfo callback) {
        if (DodgeClient.active()) callback.cancel();
    }
}
