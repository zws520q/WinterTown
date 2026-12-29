package town.winter.combatfx.mixin;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import town.winter.combatfx.dodge.DodgeServer;

@Mixin(targets = "net.sweenus.simplyswords.world.PlayerWeaponAbilityManager", remap = false)
abstract class SimplySwordsRollMixin {
    @Inject(method = "handleInput", at = @At("HEAD"), cancellable = true, require = 1)
    private static void combatfx$weaponPress(ServerPlayer player, InteractionHand hand, boolean press, CallbackInfo cb) {
        if (press && DodgeServer.unlockOrBlock(player)) cb.cancel();
    }
}
