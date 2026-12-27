package town.winter.orders.mixin;

import com.creeperyang.contactquests.data.NpcTargetResolver;
import java.util.Map;
import net.minecraft.server.level.ServerPlayer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import town.winter.orders.DailyOrders;

@Mixin(value = NpcTargetResolver.class, remap = false)
abstract class DailyTargetsMixin {
    @Inject(method = "getAvailableTargets", at = @At("RETURN"), cancellable = true)
    private void wintertown$personalAddresses(ServerPlayer player,
            CallbackInfoReturnable<Map<String, Integer>> result) {
        result.setReturnValue(DailyOrders.targets(player, result.getReturnValue()));
    }
}
