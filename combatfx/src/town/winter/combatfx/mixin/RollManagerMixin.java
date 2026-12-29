package town.winter.combatfx.mixin;

import net.minecraft.client.player.LocalPlayer;
import net.minecraft.world.entity.player.Player;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import town.winter.combatfx.client.DodgeClient;

@Mixin(targets = "net.combatroll.internals.RollManager", remap = false)
abstract class RollManagerMixin {
    @Inject(method = "isRollAvailable", at = @At("HEAD"), cancellable = true, require = 1)
    private void combatfx$rollInput(Player player, CallbackInfoReturnable<Boolean> callback) {
        if (DodgeClient.active()) callback.setReturnValue(false);
    }

    @Inject(method = "isRolling", at = @At("HEAD"), cancellable = true, require = 1)
    private void combatfx$rollTimer(CallbackInfoReturnable<Boolean> callback) {
        if (DodgeClient.active()) callback.setReturnValue(DodgeClient.acting());
    }

    @Inject(method = "tick", at = @At("HEAD"), cancellable = true, require = 1)
    private void combatfx$rollRecharge(LocalPlayer player, CallbackInfo callback) {
        if (DodgeClient.active()) callback.cancel();
    }
}
