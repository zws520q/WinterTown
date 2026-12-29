package town.winter.combatfx.mixin;

import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraftforge.common.ForgeHooks;
import net.minecraftforge.event.entity.living.ShieldBlockEvent;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.Redirect;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import town.winter.combatfx.server.scaling.BossScaling;
import town.winter.combatfx.server.CombatCues;

@Mixin(value = LivingEntity.class, remap = false)
abstract class ScalingDamageMixin {
    @Redirect(method = "m_6475_(Lnet/minecraft/world/damagesource/DamageSource;F)V",
            at = @At(value = "INVOKE", target = "Lnet/minecraftforge/common/ForgeHooks;onLivingDamage(Lnet/minecraft/world/entity/LivingEntity;Lnet/minecraft/world/damagesource/DamageSource;F)F"),
            require = 0, allow = 1)
    private float combatfx$accepted(LivingEntity entity, DamageSource source, float damage) {
        float amount = ForgeHooks.onLivingDamage(entity, source, damage);
        return BossScaling.prepare(entity, source, amount);
    }

    @Redirect(method = "m_6475_(Lnet/minecraft/world/damagesource/DamageSource;F)V",
            at = @At(value = "INVOKE", target = "Lnet/minecraft/world/entity/LivingEntity;m_21153_(F)V"),
            require = 0, allow = 1)
    private void combatfx$settled(LivingEntity entity, float health, DamageSource source, float damage) {
        float before = entity.m_21223_();
        entity.m_21153_(health);
        CombatCues.settled(entity, source, before, entity.m_21223_());
        BossScaling.committed(entity, source);
    }

    @Inject(method = "m_6475_(Lnet/minecraft/world/damagesource/DamageSource;F)V", at = @At("RETURN"), require = 0)
    private void combatfx$release(DamageSource source, float damage, CallbackInfo callback) {
        BossScaling.abandoned((LivingEntity) (Object) this, source);
    }

    @Redirect(method = "m_6469_(Lnet/minecraft/world/damagesource/DamageSource;F)Z",
            at = @At(value = "INVOKE", target = "Lnet/minecraftforge/common/ForgeHooks;onShieldBlock(Lnet/minecraft/world/entity/LivingEntity;Lnet/minecraft/world/damagesource/DamageSource;F)Lnet/minecraftforge/event/entity/living/ShieldBlockEvent;"),
            require = 0, allow = 1)
    private ShieldBlockEvent combatfx$block(LivingEntity entity, DamageSource source, float amount) {
        var result = ForgeHooks.onShieldBlock(entity, source, amount);
        if (!result.isCanceled()) {
            BossScaling.blocked(entity, source, result.getBlockedDamage());
            CombatCues.blocked(entity, source, result.getBlockedDamage());
        }
        return result;
    }
}
