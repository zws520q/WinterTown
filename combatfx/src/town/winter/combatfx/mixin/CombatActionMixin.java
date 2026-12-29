package town.winter.combatfx.mixin;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import town.winter.combatfx.dodge.DodgeServer;
import town.winter.combatfx.server.CombatCues;

@Mixin(value = LivingEntity.class, remap = false)
abstract class CombatActionMixin {
    @Inject(method = "m_6672_", at = @At("HEAD"), cancellable = true, require = 1)
    private void combatfx$beforeUse(InteractionHand hand, CallbackInfo callback) {
        if ((Object)this instanceof ServerPlayer p && DodgeServer.unlockOrBlock(p)) callback.cancel();
    }

    @Inject(method = "m_6672_", at = @At("RETURN"), require = 1)
    private void combatfx$afterUse(InteractionHand hand, CallbackInfo callback) {
        if ((Object)this instanceof ServerPlayer p) CombatCues.raised(p);
    }

    @Inject(method = "m_5810_", at = @At("HEAD"), require = 1)
    private void combatfx$endUse(CallbackInfo callback) {
        if ((Object)this instanceof ServerPlayer p) CombatCues.lowered(p);
    }
}
