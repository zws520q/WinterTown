package town.winter.combatfx.mixin;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import town.winter.combatfx.compat.RevivalHooks;

@Pseudo
@Mixin(targets = "twilightforest.item.LifedrainScepterItem", remap = false)
abstract class LifedrainTargetMixin {
    @Inject(method = "getPlayerLookTarget(Lnet/minecraft/world/level/Level;Lnet/minecraft/world/entity/LivingEntity;)Lnet/minecraft/world/entity/Entity;",
            at = @At("RETURN"), cancellable = true, require = 0, allow = 1)
    private void combatfx$skipKnockedOut(Level level, LivingEntity caster, CallbackInfoReturnable<Entity> result) {
        if (result.getReturnValue() instanceof ServerPlayer victim && RevivalHooks.canHalt(victim, caster, null)) {
            caster.m_5810_();
            result.setReturnValue(null);
        }
    }
}
