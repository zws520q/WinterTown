package town.winter.combatfx.server;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import java.util.WeakHashMap;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraftforge.common.util.FakePlayer;
import net.minecraftforge.event.entity.ProjectileImpactEvent;
import net.minecraftforge.event.entity.living.LivingAttackEvent;
import net.minecraftforge.event.entity.living.LivingEvent.LivingTickEvent;
import net.minecraftforge.event.entity.player.AttackEntityEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.registries.ForgeRegistries;
import town.winter.combatfx.CombatNetwork;
import town.winter.combatfx.server.scaling.BossScaling;

public final class BossFeedback {
    private static final double DISTANCE_SQUARED = 48 * 48;
    private static final int PARTICIPATION_TICKS = 200;
    private static final Map<String, BossTransitions> ADAPTERS = Map.of(
            "lost_aether_content:aerwhale_king", BossTransitions.AERWHALE,
            "goety:minister", BossTransitions.MINISTRY,
            "cataclysm:ender_guardian", BossTransitions.ENDER_GUARDIAN,
            "twilightforest:hydra", BossTransitions.HYDRA_HEADS);

    private static final Map<Entity, Map<UUID, Long>> PRECISE_PARTICIPANTS = new WeakHashMap<>();
    private final Map<Entity, Observation> observations = new WeakHashMap<>();

    private static final class Observation {
        final Map<UUID, Long> participants = new HashMap<>();
        long previousTick = Long.MIN_VALUE;
        int state;
    }

    @SubscribeEvent
    public void onTick(LivingTickEvent event) {
        if (!(event.getEntity() instanceof Mob boss)
                || !(boss.m_9236_() instanceof ServerLevel level) || !boss.m_6084_()) return;
        BossTransitions adapter = adapter(boss);
        if (adapter == null) return;
        long tick = level.m_46467_();
        if (boss.m_5448_() instanceof ServerPlayer target) participate(boss, target);
        var data = boss.m_20240_(new CompoundTag());
        if (!data.m_128425_(adapter.stateKey, 99)) return;
        var observed = observations.computeIfAbsent(boss, key -> new Observation());
        int current = data.m_128451_(adapter.stateKey);
        int previous = observed.state;
        long previousTick = observed.previousTick;
        observed.state = current;
        observed.previousTick = tick;
        observed.participants.values().removeIf(expiry -> expiry < tick);
        if (previousTick != tick - 1) return;
        int kind = adapter.transition(previous, current);
        if (kind < 0) return;
        var signal = new CombatNetwork.Signal(kind, boss.m_19879_(), adapter.payload(previous, current));
        for (ServerPlayer player : level.m_6907_()) {
            if (observed.participants.containsKey(player.m_20148_())
                    && player.m_20280_(boss) <= DISTANCE_SQUARED) {
                if (!player.m_19880_().contains("wt_quiet") && !player.m_19880_().contains("wt_mute"))
                    CombatNetwork.send(player, signal);
                if (kind == CombatNetwork.WHALE || kind == CombatNetwork.MINISTER
                        || kind == CombatNetwork.GUARDIAN)
                    StoryEvents.first(player, "combatfx:first_shield_break");
            }
        }
    }

    @SubscribeEvent
    public void attack(AttackEntityEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) participate(event.getTarget(), player);
    }

    @SubscribeEvent
    public void projectile(ProjectileImpactEvent event) {
        if (event.getProjectile().m_19749_() instanceof ServerPlayer player
                && event.getRayTraceResult() instanceof EntityHitResult hit) participate(hit.m_82443_(), player);
    }

    @SubscribeEvent
    public void damage(LivingAttackEvent event) {
        Entity attacker = event.getSource().m_7639_();
        if (attacker instanceof ServerPlayer player) participate(event.getEntity(), player);
        if (event.getEntity() instanceof ServerPlayer player && attacker != null) participate(attacker, player);
    }

    private void participate(Entity entity, ServerPlayer player) {
        while (entity instanceof net.minecraftforge.entity.PartEntity<?> part) entity = part.getParent();
        if (!(entity.m_9236_() instanceof ServerLevel level) || player.m_9236_() != level
                || !player.m_6084_() || player.m_5833_() || player.m_20280_(entity) > DISTANCE_SQUARED) return;
        if (BossShieldEvents.tracked(entity)) {
            recordPrecise(entity, player);
            return;
        }
        if (adapter(entity) == null) return;
        observations.computeIfAbsent(entity, key -> new Observation()).participants
                .put(player.m_20148_(), level.m_46467_() + PARTICIPATION_TICKS);
    }

    static void recordPrecise(Entity boss, ServerPlayer player) {
        if (!(boss.m_9236_() instanceof ServerLevel level) || !eligible(boss, player)) return;
        var participants = PRECISE_PARTICIPANTS.computeIfAbsent(boss, key -> new HashMap<>());
        long tick = level.m_46467_();
        participants.values().removeIf(expiry -> expiry < tick);
        participants.put(player.m_20148_(), tick + PARTICIPATION_TICKS);
    }

    static String shieldRecipient(Entity boss, ServerPlayer player, long tick) {
        if (player instanceof FakePlayer) return "FAKE_PLAYER";
        if (player.m_9236_() != boss.m_9236_()) return "OTHER_DIMENSION";
        if (!player.m_6084_() || player.m_5833_() || BossScaling.isKnockedOut(player)) return "INELIGIBLE";
        if (player.m_20280_(boss) > DISTANCE_SQUARED) return "OUT_OF_RANGE";
        if (PRECISE_PARTICIPANTS.getOrDefault(boss, Map.of())
                .getOrDefault(player.m_20148_(), Long.MIN_VALUE) < tick) return "NO_PARTICIPATION";
        if (player.m_19880_().contains("wt_quiet") || player.m_19880_().contains("wt_mute")) return "OPT_OUT";
        return "ELIGIBLE";
    }

    private static boolean eligible(Entity boss, ServerPlayer player) {
        return player.m_9236_() == boss.m_9236_() && !(player instanceof FakePlayer)
                && player.m_6084_() && !player.m_5833_() && !BossScaling.isKnockedOut(player)
                && player.m_20280_(boss) <= DISTANCE_SQUARED;
    }

    private static BossTransitions adapter(Entity entity) {
        var id = ForgeRegistries.ENTITY_TYPES.getKey(entity.m_6095_());
        return id == null ? null : ADAPTERS.get(id.toString());
    }
}
