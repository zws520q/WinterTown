package town.winter.combatfx.compat;

import java.util.Map;
import java.util.UUID;
import java.util.WeakHashMap;
import net.blay09.mods.balm.api.Balm;
import net.blay09.mods.hardcorerevival.HardcoreRevival;
import net.blay09.mods.hardcorerevival.api.HardcoreRevivalAPI;
import net.blay09.mods.hardcorerevival.api.PlayerRescuedEvent;
import net.blay09.mods.hardcorerevival.config.HardcoreRevivalConfig;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.TagKey;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.living.LivingAttackEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.registries.ForgeRegistries;
import town.winter.combatfx.CombatFx;
import town.winter.combatfx.CombatNetwork;

public final class RevivalHooks {
    private static final ResourceLocation DRAIN_ID = new ResourceLocation("twilightforest", "lifedrain");
    private static final ResourceLocation ITEM_ID = new ResourceLocation("twilightforest", "lifedrain_scepter");
    private static final ResourceKey<DamageType> DRAIN = ResourceKey.m_135785_(Registries.f_268580_, DRAIN_ID);
    private static final TagKey<DamageType> BYPASS = TagKey.m_203882_(Registries.f_268580_,
            new ResourceLocation("hardcorerevival", "bypasses_knockout"));
    private record Rescue(UUID target, int entityId, int elapsed) {}
    private final Map<ServerPlayer, Rescue> active = new WeakHashMap<>();
    private static boolean lifedrain;
    private static boolean rescue = true;

    public static void install(boolean twilightPresent) {
        var adapter = new RevivalHooks();
        try {
            Balm.getEvents().onEvent(PlayerRescuedEvent.class, adapter::finished);
            MinecraftForge.EVENT_BUS.register(adapter);
            lifedrain = twilightPresent;
            town.winter.combatfx.server.scaling.BossScaling.registerRevivalState(HardcoreRevivalAPI::isKnockedOut);
        } catch (LinkageError | RuntimeException error) {
            rescue = false;
            CombatFx.LOG.warn("CombatFX Revival adapter unavailable", error);
        }
    }

    public static boolean canHalt(ServerPlayer victim, LivingEntity caster, DamageSource source) {
        if (!lifedrain || caster == victim || !caster.m_6117_()
                || !ITEM_ID.equals(ForgeRegistries.ITEMS.getKey(caster.m_21211_().m_41720_()))) return false;
        try {
            if (!HardcoreRevivalAPI.isKnockedOut(victim)) return false;
            if (HardcoreRevivalConfig.getActive().instantDeathSources.contains(DRAIN_ID.toString())) return false;
            var registry = victim.m_9236_().m_9598_().m_175515_(Registries.f_268580_);
            var type = registry.m_246971_(DRAIN);
            return !type.m_203656_(BYPASS) && !type.m_203656_(DamageTypeTags.f_268738_)
                    && (source == null || source.m_276093_(DRAIN));
        } catch (LinkageError | RuntimeException error) {
            lifedrain = false;
            CombatFx.LOG.warn("CombatFX lifedrain protection disabled", error);
            return false;
        }
    }

    @SubscribeEvent
    public void earlyAttack(LivingAttackEvent event) {
        var source = event.getSource();
        if (event.getEntity() instanceof ServerPlayer victim
                && source.m_7639_() instanceof LivingEntity caster
                && source.m_7640_() == caster && canHalt(victim, caster, source)) {
            event.setCanceled(true);
            // Swallow the attack without changing the victim or replaying a damage event.
            caster.m_5810_();
        }
    }

    @SubscribeEvent
    public void rescueTick(TickEvent.PlayerTickEvent event) {
        if (!rescue || event.phase != TickEvent.Phase.END || !(event.player instanceof ServerPlayer player)
                || !CombatNetwork.present(player)) return;
        try {
            var data = HardcoreRevival.getRevivalData(player);
            UUID target = data.getRescueTargetId();
            Rescue last = active.get(player);
            if (target == null) {
                if (last != null) cancel(player, last);
                return;
            }
            int elapsed = data.getRescueTime();
            if (last != null && (!last.target().equals(target) || elapsed < last.elapsed())) {
                cancel(player, last);
                last = null;
            }
            var victim = player.m_284548_().m_8791_(target);
            if (!(victim instanceof ServerPlayer candidate) || !HardcoreRevivalAPI.isKnockedOut(candidate)) {
                if (last != null) cancel(player, last);
                return;
            }
            int entityId = victim.m_19879_();
            int configured = Math.max(1, HardcoreRevivalConfig.getActive().rescueActionTicks);
            active.put(player, new Rescue(target, entityId, elapsed));
            if (last == null || (elapsed != last.elapsed() && elapsed % 4 == 0)) {
                int progress = (int) Math.min(999, 1000L * Math.max(0, elapsed) / configured);
                CombatNetwork.send(player, new CombatNetwork.Signal(CombatNetwork.RESCUE, entityId, progress));
            }
        } catch (LinkageError | RuntimeException error) {
            rescue = false;
            active.clear();
            CombatFx.LOG.warn("CombatFX rescue HUD synchronization disabled", error);
        }
    }

    private void cancel(ServerPlayer player, Rescue last) {
        active.remove(player);
        CombatNetwork.send(player, new CombatNetwork.Signal(CombatNetwork.CANCEL, last.entityId(), 0));
    }

    private void finished(PlayerRescuedEvent event) {
        if (!(event.getRescuer() instanceof ServerPlayer player)) return;
        if (event.getPlayer() instanceof ServerPlayer victim) {
            town.winter.combatfx.server.scaling.BossScaling.rescued(victim, player);
            town.winter.combatfx.server.StoryEvents.first(player, "combatfx:first_teammate_rescue");
        }
        if (!rescue) return;
        active.remove(player);
        CombatNetwork.send(player, new CombatNetwork.Signal(CombatNetwork.RESCUED, event.getPlayer().m_19879_(), 1000));
    }
}
