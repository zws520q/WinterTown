package town.winter.combatfx.mixin;

import net.minecraft.client.gui.Gui;
import net.minecraft.network.chat.Component;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import town.winter.combatfx.client.CueClient;

@Mixin(value = Gui.class, remap = false)
abstract class LegacyVictoryTitleMixin {
    @Inject(method = "m_168714_", at = @At("HEAD"), cancellable = true, require = 1)
    private void combatfx$replaceVictory(Component component, CallbackInfo callback) {
        if (CueClient.consumeTitle(component)) callback.cancel();
    }
}
