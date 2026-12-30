package town.winter.combatfx.mixin;

import net.minecraft.world.damagesource.DamageSource;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;
import town.winter.combatfx.server.BossShieldEvents;
import twilightforest.entity.boss.Lich;

@Mixin(value = Lich.class, remap = false)
abstract class LichShieldMixin {
    @Redirect(method = "m_6469_(Lnet/minecraft/world/damagesource/DamageSource;F)Z",
            at = @At(value = "INVOKE", target = "Ltwilightforest/entity/boss/Lich;setShieldStrength(I)V"),
            require = 1, allow = 1)
    private void combatfx$shieldLayer(Lich boss, int value, DamageSource source, float amount) {
        int before = boss.getShieldStrength();
        boss.setShieldStrength(value);
        if (!boss.isShadowClone()) BossShieldEvents.lichLayer(boss, source, before, boss.getShieldStrength());
    }
}
