package town.winter.combatfx.mixin;

import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.entity.ai.goal.MeleeAttackGoal;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;
import town.winter.combatfx.dodge.DodgeServer;

@Mixin(value = MeleeAttackGoal.class, remap = false)
abstract class LateMeleeMixin {
    @Shadow protected abstract double m_6639_(LivingEntity target);

    @Redirect(method = "m_6739_", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/entity/PathfinderMob;m_7327_(Lnet/minecraft/world/entity/Entity;)Z"),
            require = 1, allow = 1)
    private boolean combatfx$lateStrike(PathfinderMob attacker, Entity target) {
        return target instanceof LivingEntity living
                ? DodgeServer.melee(this, attacker, target, m_6639_(living))
                : attacker.m_7327_(target);
    }
}
