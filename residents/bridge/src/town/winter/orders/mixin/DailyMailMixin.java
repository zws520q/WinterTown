package town.winter.orders.mixin;

import com.creeperyang.contactquests.mailbox.PostboxRouting;
import net.minecraft.server.level.ServerPlayer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import town.winter.orders.DailyOrders;

@Mixin(value = PostboxRouting.class, remap = false)
abstract class DailyMailMixin {
    // Handle exact personal addresses in both the search and direct-send paths,
    // including a stale selection after another parcel filled the order.
    @Inject(method = {"send", "intercept"}, at = @At("HEAD"), cancellable = true, require = 2)
    private static void wintertown$personalMail(ServerPlayer player, String name,
                                               CallbackInfoReturnable<Boolean> result) {
        if (DailyOrders.receive(player, name)) result.setReturnValue(true);
    }
}
