package town.winter.combatfx.mixin;

import com.github.L_Ender.cataclysm.entity.AnimationMonster.BossMonsters.Ignis_Entity;
import net.minecraft.world.damagesource.DamageSource;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.Redirect;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import town.winter.combatfx.server.BossShieldEvents;

@Mixin(value = Ignis_Entity.class, remap = false)
abstract class IgnisShieldMixin {
    @Redirect(method = "m_6469_(Lnet/minecraft/world/damagesource/DamageSource;F)Z",
            at = @At(value = "INVOKE", target = "Lcom/github/L_Ender/cataclysm/entity/AnimationMonster/BossMonsters/Ignis_Entity;setShieldDurability(I)V"),
            require = 1, allow = 1)
    private void combatfx$shieldCrack(Ignis_Entity boss, int value, DamageSource source, float amount) {
        int before = boss.getShieldDurability();
        boss.setShieldDurability(value);
        BossShieldEvents.ignisCrack(boss, source, before, boss.getShieldDurability(), boss.getAnimationTick());
    }

    @Inject(method = "ShieldExplode(FFF)V", at = @At("RETURN"), require = 1)
    private void combatfx$shieldExplosion(float radius, float damage, float knockback, CallbackInfo callback) {
        var boss = (Ignis_Entity) (Object) this;
        int frame = boss.getAnimationTick();
        boolean attackBreak = frame == 25 && boss.getAnimation() == Ignis_Entity.BREAK_THE_SHIELD;
        boolean phaseBreak = frame == 58 && boss.getAnimation() == Ignis_Entity.PHASE_3;
        if (attackBreak || phaseBreak) {
            BossShieldEvents.ignisExplosion(boss, frame, boss.getIsShieldBreak(),
                    attackBreak ? "BREAK_THE_SHIELD" : "PHASE_3");
        }
    }
}
