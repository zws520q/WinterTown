package town.winter.combatfx.mixin;

import net.minecraft.server.level.ServerPlayer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import town.winter.combatfx.server.StoryEvents;

@Mixin(targets = "town.winter.orders.TownOrders", remap = false)
abstract class TownParcelStoryMixin {
    @Inject(method = "credit", at = @At("RETURN"), require = 1)
    private static void combatfx$story(ServerPlayer player, String resident, String faction, int accepted, CallbackInfo callback) {
        if (accepted > 0) StoryEvents.first(player, "wintertown:first_parcel_delivered");
    }
}
