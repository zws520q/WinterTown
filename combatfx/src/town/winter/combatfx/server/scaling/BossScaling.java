package town.winter.combatfx.server.scaling;

import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.WeakHashMap;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.OwnableEntity;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraftforge.common.util.FakePlayer;
import net.minecraftforge.entity.PartEntity;
import net.minecraftforge.event.entity.EntityJoinLevelEvent;
import net.minecraftforge.event.entity.EntityLeaveLevelEvent;
import net.minecraftforge.event.entity.living.LivingEvent.LivingTickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.ModList;
import net.minecraftforge.registries.ForgeRegistries;
import town.winter.combatfx.CombatFx;
import town.winter.combatfx.CombatNetwork;
import java.util.function.Predicate;

public final class BossScaling {
    private static final String STATE = "WinterTownCombatFxFight";
    private static final UUID MODIFIER_ID = UUID.fromString("a914b23e-1092-4ac5-8fef-851741ab1c3a");
    private static final String MODIFIER_NAME = "wintertown_combatfx.boss_health";
    private static final boolean LAB = Boolean.getBoolean("wintertown.combatfx.labFixtures");
    private static final BossProfiles.Profile ROLLING_FIXTURE =
            new BossProfiles.Profile("minecraft", "1.20.1", BossProfiles.Readiness.VERIFIED, false);
    private static final BossProfiles.Profile PHASE_FIXTURE =
            new BossProfiles.Profile("minecraft", "1.20.1", BossProfiles.Readiness.VERIFIED, true);
    private static final Set<ResourceKey<DamageType>> ORDINARY_DAMAGE = Set.of(
            vanilla("player_attack"), vanilla("arrow"), vanilla("trident"), vanilla("mob_attack"));
    private static final Map<Mob, Fight> FIGHTS = new WeakHashMap<>();
    private static Predicate<ServerPlayer> revivalState;

    public static boolean participant(Mob mob, ServerPlayer p) {
        var fight = FIGHTS.get(mob);
        return fight != null && fight.members.hasCredit(p.m_20148_());
    }

    public static void registerRevivalState(Predicate<ServerPlayer> predicate) { revivalState = predicate; }
    public static boolean isKnockedOut(ServerPlayer player) { return knockedOut(player); }

    private static boolean knockedOut(ServerPlayer player) {
        if (revivalState == null) return false;
        try {
            return revivalState.test(player);
        } catch (RuntimeException | LinkageError error) {
            revivalState = null;
            CombatFx.LOG.warn("CombatFX stopped writing boss scaling after Revival state became unavailable", error);
            return false;
        }
    }

    private record Home(double x, double y, double z) {
        static Home of(Mob mob) { return new Home(mob.m_20185_(), mob.m_20186_(), mob.m_20189_()); }
        boolean near(Mob mob) {
            double dx = x - mob.m_20185_();
            double dy = y - mob.m_20186_();
            double dz = z - mob.m_20189_();
            return dx * dx + dy * dy + dz * dz <= 16;
        }
    }

    private record Pending(DamageSource source, ServerPlayer player, Participation.Position position,
                           float before, double maximum,
                           HealthScale.Snapshot previousHealth, DamageRules.Decision decision,
                           DamageRules.Phase phase, long tick, boolean ordinary) {}

    private static final class Fight {
        final BossProfiles.Profile profile;
        final Participation members;
        final DamageRules rules = new DamageRules();
        final DamageRules.Settings protection;
        final Set<UUID> notified = new HashSet<>();
        Home home;
        long epoch;
        long lastCheck;
        boolean frozen;
        double baseline;
        Pending pending;

        Fight(Mob mob, BossProfiles.Profile profile, long tick) {
            this.profile = profile;
            home = Home.of(mob);
            epoch = tick;
            lastCheck = tick;
            members = new Participation(tick);
            protection = ScalingConfig.snapshot(profile);
        }
    }

    private record HealthAccess(Mob entity, AttributeInstance maxHealth) implements HealthScale.Health {
        static HealthAccess of(Mob mob) {
            var stat = mob.m_21051_(Attributes.f_22276_);
            return stat == null ? null : new HealthAccess(mob, stat);
        }

        @Override public float health() { return entity.m_21223_(); }
        @Override public double maximum() { return maxHealth.m_22135_(); }
        @Override public double sanitize(double target) { return maxHealth.m_22099_().m_6740_(target); }
        @Override public double modifier() {
            var current = maxHealth.m_22111_(MODIFIER_ID);
            if (current == null) return 0;
            if (!MODIFIER_NAME.equals(current.m_22214_())
                    || current.m_22217_() != AttributeModifier.Operation.MULTIPLY_TOTAL) return Double.NaN;
            return current.m_22218_();
        }

        @Override public void setModifier(double amount) {
            if (!Double.isFinite(modifier())) return;
            maxHealth.m_22120_(MODIFIER_ID);
            if (amount > 0) maxHealth.m_22125_(new AttributeModifier(
                    MODIFIER_ID, MODIFIER_NAME, amount, AttributeModifier.Operation.MULTIPLY_TOTAL));
        }
        @Override public void setHealth(float health) { entity.m_21153_(health); }
    }

    private static ResourceKey<DamageType> vanilla(String id) {
        return ResourceKey.m_135785_(Registries.f_268580_, new ResourceLocation("minecraft", id));
    }

    public static long writableProductionProfiles() { return BossProfiles.verifiedCount(); }

    private static BossProfiles.Profile profile(Mob mob) {
        var key = ForgeRegistries.ENTITY_TYPES.getKey(mob.m_6095_());
        if (key == null) return null;
        String id = key.toString();
        if (LAB && "minecraft:giant".equals(id) && mob.m_19880_().contains("combatfx_fixture")) {
            return mob.m_19880_().contains("combatfx_phase_fixture") ? PHASE_FIXTURE : ROLLING_FIXTURE;
        }
        var result = BossProfiles.find(id);
        if (result == null || !CombatFx.version(result.owner(), result.version())) return null;
        return result;
    }

    private static Fight track(Mob mob, ServerLevel level) {
        var existing = FIGHTS.get(mob);
        if (existing != null) return existing;
        var profile = profile(mob);
        if (profile == null) return null;
        var stats = HealthAccess.of(mob);
        if (!ScalingConfig.OBSERVE.get() && !LAB && (stats == null || !(stats.modifier() > 0))) return null;
        long now = level.m_46467_();
        var fight = new Fight(mob, profile, now);
        if (stats != null && stats.modifier() > 0) {
            var snapshot = mob.getPersistentData().m_128469_(STATE);
            fight.frozen = true; // No reliable live roster or rolling budget survives unload.
            if (!"1".equals(snapshot.m_128461_("schema"))
                    || !mob.m_20148_().toString().equals(snapshot.m_128461_("entity"))
                    || !level.m_46472_().m_135782_().toString().equals(snapshot.m_128461_("dimension"))
                    || !MODIFIER_NAME.equals(snapshot.m_128461_("attributeSource"))) {
                FIGHTS.put(mob, fight);
                return fight;
            }
            fight.epoch = snapshot.m_128454_("epoch");
            fight.baseline = snapshot.m_128459_("baseline");
            fight.members.restorePeak(snapshot.m_128451_("peak"));
            if (snapshot.m_128425_("homeX", 99)) {
                fight.home = new Home(snapshot.m_128459_("homeX"), snapshot.m_128459_("homeY"), snapshot.m_128459_("homeZ"));
            }
            fight.rules.restoreWindow(snapshot.m_128471_("phaseUsed"), snapshot.m_128454_("windowUntil"), now);
        }
        FIGHTS.put(mob, fight);
        return fight;
    }

    @SubscribeEvent
    public void joined(EntityJoinLevelEvent event) {
        if (event.getEntity() instanceof Mob mob && event.getLevel() instanceof ServerLevel level
                && track(mob, level) == null) resetModifier(mob);
    }

    @SubscribeEvent
    public void left(EntityLeaveLevelEvent event) {
        if (event.getLevel() instanceof ServerLevel && event.getEntity() instanceof Mob mob) FIGHTS.remove(mob);
    }

    @SubscribeEvent
    public void tick(LivingTickEvent event) {
        if (!(event.getEntity() instanceof Mob mob) || !(mob.m_9236_() instanceof ServerLevel level)) return;
        Fight fight = FIGHTS.get(mob);
        if (fight == null) return;
        if (!mob.m_6084_()) {
            FIGHTS.remove(mob);
            if (fight.baseline > 0) mob.getPersistentData().m_128473_(STATE);
            return;
        }
        long tick = level.m_46467_();
        if (tick % 10 != 0) return;
        if (tick - fight.lastCheck > 10) fight.members.holdReset(tick);
        fight.lastCheck = tick;
        refresh(mob, level, fight, tick);
        if (!ScalingConfig.SCALE.get()) resetModifier(mob);
        boolean targeted = mob.m_5448_() instanceof ServerPlayer target
                && position(mob, target).status() == Participation.Status.ACTIVE
                && position(mob, target).within(Participation.LEAVE_SQUARED);
        var phase = phase(mob, fight);
        boolean transitioning = fight.rules.protectionUntil() > tick
                || (phase != null && phase.status() == DamageRules.PhaseStatus.ACTIVE);
        if (fight.members.canReset(tick, fight.home.near(mob), targeted, transitioning)) {
            resetModifier(mob);
            FIGHTS.remove(mob);
        }
    }

    private static void resetModifier(Mob mob) {
        var stat = HealthAccess.of(mob);
        if (stat != null && stat.modifier() > 0 && HealthScale.change(stat, 1) != null) {
            mob.getPersistentData().m_128473_(STATE);
        }
    }

    private static void refresh(Mob mob, ServerLevel level, Fight fight, long tick) {
        fight.members.prune(id -> level.m_8791_(id) instanceof ServerPlayer player ? position(mob, player) : null, tick);
    }

    private static Participation.Position position(Mob mob, ServerPlayer player) {
        if (player instanceof FakePlayer || player.m_9236_() != mob.m_9236_() || player.f_8906_ == null
                || !player.m_6084_() || player.m_5833_() || player.m_7500_()
                || player.m_20194_().m_6846_().m_11259_(player.m_20148_()) != player) {
            return new Participation.Position(Participation.Status.INELIGIBLE, Double.POSITIVE_INFINITY);
        }
        var box = mob.m_20191_();
        double x = gap(player.m_20185_(), box.f_82288_, box.f_82291_);
        double y = gap(player.m_20186_(), box.f_82289_, box.f_82292_);
        double z = gap(player.m_20189_(), box.f_82290_, box.f_82293_);
        var status = knockedOut(player)
                ? Participation.Status.KNOCKED_OUT : Participation.Status.ACTIVE;
        return new Participation.Position(status, x * x + y * y + z * z);
    }

    private static double gap(double point, double lower, double upper) {
        return Math.max(0, Math.max(lower - point, point - upper));
    }

    private static ServerPlayer owner(Entity entity) {
        var seen = new HashSet<Entity>();
        for (int i = 0; entity != null && i < 12 && seen.add(entity); i++) {
            if (entity instanceof ServerPlayer player) return player;
            if (entity instanceof Projectile projectile) entity = projectile.m_19749_();
            else if (entity instanceof OwnableEntity owned) entity = owned.m_269323_();
            else if (entity instanceof PartEntity<?> part) entity = part.getParent();
            else return null;
        }
        return null;
    }

    private static ServerPlayer attacker(DamageSource source) {
        var causing = owner(source.m_7639_());
        var direct = owner(source.m_7640_());
        if (causing != null && direct != null && causing != direct) return null;
        return causing != null ? causing : direct;
    }

    private static boolean ordinary(DamageSource source) {
        return ORDINARY_DAMAGE.stream().anyMatch(source::m_276093_);
    }

    private static DamageRules.Phase phase(Mob mob, Fight fight) {
        if (fight.profile != PHASE_FIXTURE) return null;
        var tags = mob.m_19880_();
        var status = tags.contains("combatfx_phase_complete") ? DamageRules.PhaseStatus.COMPLETE
                : tags.contains("combatfx_phase_active") ? DamageRules.PhaseStatus.ACTIVE : DamageRules.PhaseStatus.PENDING;
        return new DamageRules.Phase(.5, false, status);
    }

    public static float prepare(LivingEntity target, DamageSource source, float amount) {
        if (!ScalingHookStatus.complete || !HealthScale.valid(amount)
                || !(target instanceof Mob mob) || !(mob.m_9236_() instanceof ServerLevel level)
                || !mob.m_6084_() || !HealthScale.valid(mob.m_21223_())) return amount;
        Fight fight = track(mob, level);
        if (fight == null || fight.pending != null) return amount;
        var player = attacker(source);
        if (player == null) return amount;
        var stat = HealthAccess.of(mob);
        if (stat == null) return amount;
        long tick = level.m_46467_();
        refresh(mob, level, fight, tick);
        var location = position(mob, player);
        if (!fight.members.eligible(player.m_20148_(), location)) return amount;
        int projected = fight.members.projected(player.m_20148_(), location);
        boolean ordinary = ordinary(source);
        var phase = phase(mob, fight);
        var decision = new DamageRules.Decision(amount, false, false);
        HealthScale.Snapshot previous = null;
        if (ordinary && projected >= 2 && canWrite(fight)) {
            double nativeMax = stat.maximum() / (1 + stat.modifier());
            if (fight.baseline > 0 && !HealthScale.close(nativeMax, fight.baseline)) fight.frozen = true;
            else {
                double modifier = HealthScale.multiplier(projected) - 1;
                if (!HealthScale.close(stat.modifier(), modifier)) {
                    previous = HealthScale.change(stat, projected);
                    if (previous == null) fight.frozen = true;
                }
                if (!fight.frozen) {
                    decision = fight.rules.decide(fight.protection, phase, tick, projected, true,
                            amount, stat.health(), stat.maximum());
                }
            }
        }
        if (decision.expired()) CombatFx.LOG.warn("CombatFX boss {} transition window expired", mob.m_20148_());
        if (decision.damage() == 0 && previous == null) return 0;
        fight.pending = new Pending(source, player, location, stat.health(), stat.maximum(), previous, decision, phase, tick, ordinary);
        return decision.damage();
    }

    private static boolean canWrite(Fight fight) {
        return ScalingConfig.SCALE.get() && fight.profile.writesAllowed() && !fight.frozen
                && (revivalState != null || !ModList.get().isLoaded("hardcorerevival"));
    }

    public static void committed(LivingEntity target, DamageSource source) {
        if (!(target instanceof Mob mob) || !(mob.m_9236_() instanceof ServerLevel level)) return;
        Fight fight = FIGHTS.get(mob);
        if (fight == null || fight.pending == null || fight.pending.source() != source) return;
        var shot = fight.pending;
        fight.pending = null;
        float lost = shot.before() - mob.m_21223_();
        int previousPeak = fight.members.peak();
        if (!HealthScale.valid(lost) || !fight.members.credit(shot.player().m_20148_(), shot.position(), shot.tick())) {
            if (!HealthScale.valid(lost) && shot.previousHealth() != null) {
                var stats = HealthAccess.of(mob);
                if (stats != null) HealthScale.rollback(stats, shot.previousHealth());
            }
            return;
        }
        if (fight.members.peak() != previousPeak) {
            CombatFx.LOG.debug("CombatFX boss {} active {}, peak {}, writes {}",
                    mob.m_20148_(), fight.members.active(), fight.members.peak(), canWrite(fight));
        }
        if (shot.ordinary()) fight.rules.record(shot.tick(), lost, shot.maximum());
        fight.rules.acknowledgeWindow(fight.protection, shot.phase(), shot.decision(), shot.tick(),
                mob.m_21223_(), shot.maximum());
        var stats = HealthAccess.of(mob);
        if (stats != null && stats.modifier() > 0 && mob.m_6084_()) {
            fight.baseline = stats.maximum() / (1 + stats.modifier());
            save(mob, level, fight);
            notifyMembers(mob, level, fight, HealthScale.tier(stats.modifier()));
        }
    }

    public static void abandoned(LivingEntity target, DamageSource source) {
        if (!(target instanceof Mob mob) || !(mob.m_9236_() instanceof ServerLevel)) return;
        Fight fight = FIGHTS.get(mob);
        if (fight == null || fight.pending == null || fight.pending.source() != source) return;
        var shot = fight.pending;
        fight.pending = null;
        if (shot.previousHealth() != null) {
            var stats = HealthAccess.of(mob);
            if (stats != null) HealthScale.rollback(stats, shot.previousHealth());
        }
    }

    public static void blocked(LivingEntity defender, DamageSource source, float amount) {
        if (!HealthScale.valid(amount) || !(defender instanceof ServerPlayer player)
                || !(player.m_9236_() instanceof ServerLevel level) || !(source.m_7639_() instanceof Mob mob)
                || mob.m_9236_() != level) return;
        Fight fight = track(mob, level);
        if (fight == null) return;
        long tick = level.m_46467_();
        refresh(mob, level, fight, tick);
        fight.members.credit(player.m_20148_(), position(mob, player), tick);
    }

    public static void rescued(ServerPlayer victim, ServerPlayer helper) {
        if (!(victim.m_9236_() instanceof ServerLevel level) || helper.m_9236_() != level) return;
        Mob intended = null;
        Fight selected = null;
        for (var entry : FIGHTS.entrySet()) {
            if (entry.getKey().m_9236_() != level || !entry.getValue().members.frozen(victim.m_20148_())
                    || !position(entry.getKey(), victim).within(Participation.LEAVE_SQUARED)) continue;
            if (selected != null) return; // A rescue cannot be unambiguously assigned to either fight.
            intended = entry.getKey();
            selected = entry.getValue();
        }
        if (selected == null) return;
        long tick = level.m_46467_();
        refresh(intended, level, selected, tick);
        if (selected.members.restoreFromRescue(victim.m_20148_(), position(intended, victim), tick)) {
            selected.members.credit(helper.m_20148_(), position(intended, helper), tick);
        }
    }

    private static void save(Mob mob, ServerLevel level, Fight fight) {
        var data = new CompoundTag();
        data.m_128356_("epoch", fight.epoch);
        data.m_128359_("dimension", level.m_46472_().m_135782_().toString());
        data.m_128359_("entity", mob.m_20148_().toString());
        data.m_128359_("attributeSource", MODIFIER_NAME);
        data.m_128347_("homeX", fight.home.x());
        data.m_128347_("homeY", fight.home.y());
        data.m_128347_("homeZ", fight.home.z());
        data.m_128347_("baseline", fight.baseline);
        data.m_128359_("schema", "1");
        data.m_128359_("protection", fight.protection.mode().name());
        data.m_128405_("peak", fight.members.peak());
        data.m_128405_("observedActive", fight.members.active());
        data.m_128379_("phaseUsed", fight.rules.phaseUsed());
        data.m_128356_("windowUntil", fight.rules.protectionUntil());
        mob.getPersistentData().m_128365_(STATE, data);
    }

    private static void notifyMembers(Mob mob, ServerLevel level, Fight fight, int tier) {
        if (!ScalingConfig.NOTICES.get() || tier < 2) return;
        fight.members.forEachActive(id -> {
            if (level.m_8791_(id) instanceof ServerPlayer player && position(mob, player).within(Participation.ENTER_SQUARED)
                    && !player.m_19880_().contains("wt_quiet") && !player.m_19880_().contains("wt_mute")
                    && CombatNetwork.present(player) && fight.notified.add(id)) {
                CombatNetwork.send(player, new CombatNetwork.Signal(CombatNetwork.BOSS_SCALE, mob.m_19879_(), tier));
            }
        });
    }
}
