package town.winter.combatfx.mixin;

import net.minecraft.network.protocol.Packet;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import town.winter.combatfx.server.CombatCues;

@Mixin(value = ServerGamePacketListenerImpl.class, remap = false)
abstract class CueDeliveryMixin {
    @Shadow public ServerPlayer f_9743_;

    @Inject(method = "m_9829_", at = @At("HEAD"), require = 1)
    private void combatfx$oldDelivery(Packet<?> packet, CallbackInfo callback) {
        CombatCues.originalDelivery(f_9743_, packet);
    }
}
