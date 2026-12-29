package town.winter.combatfx.mixin;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import net.minecraftforge.common.ForgeHooks;
import net.minecraftforge.event.entity.player.CriticalHitEvent;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.Redirect;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import town.winter.combatfx.server.CombatCues;

@Mixin(value = Player.class, remap = false)
abstract class PlayerAttackMixin {
    @Inject(method = "m_5706_", at = @At("HEAD"), require = 1)
    private void combatfx$begin(Entity target, CallbackInfo callback) {
        if ((Object)this instanceof ServerPlayer p) CombatCues.attack(p, target);
    }

    @Redirect(method = "m_5706_", at = @At(value = "INVOKE",
            target = "Lnet/minecraftforge/common/ForgeHooks;getCriticalHit(Lnet/minecraft/world/entity/player/Player;Lnet/minecraft/world/entity/Entity;ZF)Lnet/minecraftforge/event/entity/player/CriticalHitEvent;"),
            require = 1, allow = 1)
    private CriticalHitEvent combatfx$critical(Player player, Entity target, boolean vanilla, float multiplier) {
        var result = ForgeHooks.getCriticalHit(player, target, vanilla, multiplier);
        if (player instanceof ServerPlayer p) CombatCues.critical(p, target, result != null);
        return result;
    }

    @Inject(method = "m_5706_", at = @At("RETURN"), require = 1)
    private void combatfx$end(Entity target, CallbackInfo callback) {
        if ((Object)this instanceof ServerPlayer p) CombatCues.attackComplete(p);
    }
}
