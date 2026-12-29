package town.winter.combatfx.mixin;

import com.oe.rehooked.handlers.hook.def.ICommonPlayerHookHandler;
import net.minecraft.server.level.ServerPlayer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import town.winter.combatfx.dodge.DodgeServer;

@Mixin(targets = "com.oe.rehooked.handlers.hook.server.SPlayerHookHandler", remap = false)
abstract class RehookedRollMixin {
    @org.spongepowered.asm.mixin.Shadow public abstract void shootFromRotation(float yaw, float pitch);

    @Inject(method = "shootFromRotation", at = @At("HEAD"), cancellable = true, require = 1)
    private void combatfx$fireDuringRoll(float yaw, float pitch, CallbackInfo callback) {
        var owner = ((ICommonPlayerHookHandler) this).getOwner().orElse(null);
        if (owner instanceof ServerPlayer player
                && DodgeServer.bufferFollowUp(player, () -> shootFromRotation(yaw, pitch))) callback.cancel();
    }
}
