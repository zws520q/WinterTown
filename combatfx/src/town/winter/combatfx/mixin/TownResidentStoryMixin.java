package town.winter.combatfx.mixin;

import net.minecraft.server.level.ServerPlayer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import town.winter.combatfx.server.StoryEvents;

@Mixin(targets = "town.winter.orders.TownVisits", remap = false)
abstract class TownResidentStoryMixin {
    @Inject(method = "confirm", at = @At(value = "INVOKE", shift = At.Shift.AFTER,
            target = "Ltown/winter/orders/TownData;assign(Lnet/minecraft/server/level/ServerLevel;Ljava/lang/String;Lnet/minecraft/core/BlockPos;)V"),
            require = 1)
    private static void combatfx$story(ServerPlayer player, String id, java.util.UUID guest, net.minecraft.core.BlockPos selected, CallbackInfo callback) {
        StoryEvents.first(player, "wintertown:first_resident_moved_in");
    }
}
