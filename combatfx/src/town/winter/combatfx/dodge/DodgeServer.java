package town.winter.combatfx.dodge;

import java.util.HashMap;
import java.util.Iterator;
import java.util.Map;
import java.util.WeakHashMap;
import net.combatroll.CombatRoll;
import net.combatroll.api.EntityAttributes_CombatRoll;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ClientboundSetEntityMotionPacket;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.entity.ai.goal.ZombieAttackGoal;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.common.util.FakePlayer;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.living.LivingAttackEvent;
import net.minecraftforge.event.entity.living.LivingEvent;
import net.minecraftforge.event.entity.player.AttackEntityEvent;
import net.minecraftforge.event.entity.player.PlayerEvent;
import net.minecraftforge.event.entity.player.PlayerInteractEvent;
import net.minecraftforge.event.server.ServerStartedEvent;
import net.minecraftforge.event.server.ServerStoppedEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.registries.ForgeRegistries;
import town.winter.combatfx.CombatFx;
import town.winter.combatfx.server.CombatCues;
import town.winter.combatfx.server.scaling.BossScaling;
import town.winter.combatfx.server.scaling.ScalingConfig;

public final class DodgeServer {
    private static final String SAVE = "WinterTownCombatFxDodge";
    private static final ResourceKey<DamageType> MOB_ATTACK = damage("mob_attack");
    private static final ResourceKey<DamageType> ARROW = damage("arrow");
    private static final ResourceLocation SHIELD = new ResourceLocation("minecraft", "shield");
    private static final ResourceLocation ZOMBIE = new ResourceLocation("minecraft", "zombie");
    private static final Map<ServerPlayer, PlayerRoll> PLAYERS = new WeakHashMap<>();
    private static final Map<PathfinderMob, LateHit> LATE = new HashMap<>();
    private static volatile boolean active;
    public static boolean publishHook;
    public static boolean lateHook;
    private static int nextSession;

    private record Intent(DodgeNetwork.Input packet, long until) {}
    private record FollowUp(Runnable action, Object level, int slot,
                            net.minecraft.world.item.ItemStack item, long expires) {}
    private record LateHit(PathfinderMob mob, ServerPlayer target, long due, double reach) {
        boolean valid() {
            return mob.m_6084_() && target.m_6084_() && mob.m_9236_() == target.m_9236_()
                    && mob.m_5448_() == target && !mob.m_6060_() && mob.m_21205_().m_41619_()
                    && mob.m_20280_(target) <= reach && mob.m_142582_(target) && live(target);
        }
    }

    private static final class PlayerRoll {
        final DodgeState state;
        final int session = ++nextSession;
        int lastSequence;
        int lastInputTick = Integer.MIN_VALUE;
        long lastGround = Long.MIN_VALUE / 2;
        boolean leftByJump;
        boolean coyoteUsed;
        boolean sentPerfect;
        Vec3 origin = Vec3.f_82478_;
        float yaw;
        Intent pending;
        FollowUp followUp;

        PlayerRoll(DodgeState state) { this.state = state; }
    }

    private static ResourceKey<DamageType> damage(String id) {
        return ResourceKey.m_135785_(Registries.f_268580_, new ResourceLocation("minecraft", id));
    }

    public static boolean active() { return active; }
    public static boolean live(ServerPlayer p) {
        return !(p instanceof FakePlayer) && !p.m_5833_() && !p.m_7500_() && p.m_6084_()
                && !BossScaling.isKnockedOut(p);
    }

    @SubscribeEvent
    public void started(ServerStartedEvent event) {
        if (!ScalingConfig.DODGE.get()) return;
        if (!CombatFx.version("combatroll", "1.3.3+1.20.1") || !publishHook || !lateHook) {
            throw new IllegalStateException("CombatFX dodge enabled but the pinned native roll and melee bridges are unavailable");
        }
        active = true;
        CombatFx.LOG.info("CombatFX dodge active: authoritative roll publish gate and zombie melee hook attached");
    }

    @SubscribeEvent
    public void stopped(ServerStoppedEvent event) {
        active = false;
        PLAYERS.clear();
        LATE.clear();
    }

    @SubscribeEvent
    public void joined(PlayerEvent.PlayerLoggedInEvent event) {
        if (!(event.getEntity() instanceof ServerPlayer player) || player instanceof FakePlayer) return;
        if (active && !DodgeNetwork.present(player)) {
            player.f_8906_.m_9942_(Component.m_237113_("WinterTown 0.7.6 / CombatFX 0.5.0 required"));
            return;
        }
        if (active) update(player, state(player), DodgeNetwork.SYNC, 0, (short) 0, (short) 0);
    }

    @SubscribeEvent
    public void changedDimension(PlayerEvent.PlayerChangedDimensionEvent event) {
        if (active && event.getEntity() instanceof ServerPlayer player) {
            var old = PLAYERS.remove(player);
            if (old != null) persist(player, old);
            update(player, state(player), DodgeNetwork.SYNC, 0, (short) 0, (short) 0);
        }
    }

    @SubscribeEvent
    public void clone(PlayerEvent.Clone event) {
        if (active && !event.isWasDeath() && event.getOriginal() instanceof ServerPlayer player && PLAYERS.containsKey(player)) {
            persist(player, PLAYERS.get(player));
            event.getEntity().getPersistentData().m_128365_(SAVE, player.getPersistentData().m_128469_(SAVE).m_6426_());
        }
    }

    @SubscribeEvent
    public void respawn(PlayerEvent.PlayerRespawnEvent event) {
        if (active && event.getEntity() instanceof ServerPlayer player)
            update(player, state(player), DodgeNetwork.SYNC, 0, (short) 0, (short) 0);
    }

    @SubscribeEvent
    public void left(PlayerEvent.PlayerLoggedOutEvent event) {
        if (!(event.getEntity() instanceof ServerPlayer player)) return;
        var roll = PLAYERS.remove(player);
        if (roll != null) persist(player, roll);
    }

    private static int now(ServerPlayer player) { return player.m_20194_().m_129921_(); }

    private static int limit(ServerPlayer player) {
        double value = player.m_21133_(EntityAttributes_CombatRoll.COUNT);
        return Double.isFinite(value) && value >= 1 ? (int) Math.min(DodgeState.MAX_CHARGES - 2, value) + 2 : 0;
    }

    private static int recharge(ServerPlayer player) {
        double value = player.m_21133_(EntityAttributes_CombatRoll.RECHARGE);
        if (!Double.isFinite(value) || value <= 0) return 2400;
        return (int) Math.max(12, Math.min(2400, Math.round(CombatRoll.config.roll_cooldown * 400.0 / value)));
    }

    private static PlayerRoll state(ServerPlayer player) {
        return PLAYERS.computeIfAbsent(player, p -> {
            int max = limit(p);
            int interval = recharge(p);
            var persistent = p.getPersistentData();
            if (!persistent.m_128441_(SAVE)) return new PlayerRoll(new DodgeState(now(p), max, interval));
            var previous = persistent.m_128469_(SAVE);
            int denominator = Math.max(1, previous.m_128451_("recharge"));
            int savedProgress = Math.max(0, Math.min(denominator - 1, previous.m_128451_("progress")));
            int scaled = (int) ((long) savedProgress * interval / denominator);
            return new PlayerRoll(new DodgeState(now(p), max, interval, previous.m_128451_("charges"),
                    scaled, previous.m_128451_("wait")));
        });
    }

    private static void persist(ServerPlayer player, PlayerRoll roll) {
        var nbt = new net.minecraft.nbt.CompoundTag();
        nbt.m_128405_("charges", roll.state.charges());
        nbt.m_128405_("progress", roll.state.progress());
        nbt.m_128405_("recharge", roll.state.recharge());
        nbt.m_128405_("wait", roll.state.remaining());
        player.getPersistentData().m_128365_(SAVE, nbt);
    }

    private static boolean grounded(ServerPlayer player) {
        return player.m_20096_()
                && !player.m_9236_().m_45756_(player, player.m_20191_().m_82386_(0, -.0625, 0));
    }

    private static boolean hardBlocked(ServerPlayer player) {
        return !live(player) || player.m_20159_() || player.m_5803_() || player.m_6069_() || player.m_20143_()
                || player.m_6147_() || player.m_21224_() || player.m_150110_().f_35935_;
    }

    private static boolean ordinaryShield(ServerPlayer player) {
        return player.m_6117_() && SHIELD.equals(ForgeRegistries.ITEMS.getKey(player.m_21211_().m_41720_()));
    }

    private static boolean hookBusy(ServerPlayer player) {
        return CombatFx.version("rehooked", "1.8.3-1.20.1") && com.oe.rehooked.utils.HandlerHelper.getHookHandler(player)
                .map(hooks -> !hooks.getHooks().isEmpty() || hooks.shouldMoveThisTick()).orElse(false);
    }

    private static boolean ready(ServerPlayer p, PlayerRoll roll, boolean ground, int now) {
        if (!roll.state.canStart() || hardBlocked(p) || hookBusy(p) || p.m_6117_() && !ordinaryShield(p)) return false;
        return ground || !roll.leftByJump && !roll.coyoteUsed && p.m_20184_().f_82480_ <= 0
                && now - roll.lastGround >= 1 && now - roll.lastGround <= DodgeState.COYOTE;
    }

    private static boolean step(ServerPlayer player, PlayerRoll roll, boolean ground, int now) {
        int charges = roll.state.charges();
        int max = roll.state.limit();
        int interval = roll.state.recharge();
        roll.state.advance(now);
        roll.state.attributes(limit(player), recharge(player));
        if (ground) {
            roll.lastGround = now;
            roll.leftByJump = false;
            roll.coyoteUsed = false;
        } else if (player.m_20184_().f_82480_ > 0) {
            roll.leftByJump = true;
        }
        if (hardBlocked(player)) roll.state.cancelAction();
        return charges != roll.state.charges() || max != roll.state.limit() || interval != roll.state.recharge();
    }

    static void input(ServerPlayer player, DodgeNetwork.Input packet) {
        if (!active || !DodgeNetwork.present(player)) return;
        PlayerRoll roll = state(player);
        int tick = now(player);
        if (packet.session() != roll.session || packet.sequence() <= roll.lastSequence) return;
        if (roll.lastInputTick == tick) {
            roll.lastSequence = packet.sequence();
            update(player, roll, DodgeNetwork.REJECTED, packet.sequence(), (short) 0, (short) 0);
            return;
        }
        roll.lastInputTick = tick;
        roll.lastSequence = packet.sequence();
        if (roll.pending != null) reject(player, roll);
        roll.pending = new Intent(packet, (long) tick + packet.budget());
        boolean ground = grounded(player);
        step(player, roll, ground, tick);
        attempt(player, roll, ground, tick);
    }

    private static void reject(ServerPlayer player, PlayerRoll roll) {
        if (roll.pending == null) return;
        int seq = roll.pending.packet().sequence();
        roll.pending = null;
        update(player, roll, DodgeNetwork.REJECTED, seq, (short) 0, (short) 0);
    }

    private static void attempt(ServerPlayer player, PlayerRoll roll, boolean ground, int tick) {
        if (roll.pending == null) return;
        if (hardBlocked(player) || tick > roll.pending.until()) {
            reject(player, roll);
            return;
        }
        if (!ready(player, roll, ground, tick)) return;
        var intent = roll.pending.packet();
        double distance = player.m_21133_(EntityAttributes_CombatRoll.DISTANCE);
        if (!Double.isFinite(distance) || distance <= 0) {
            reject(player, roll);
            return;
        }
        Vec3 horizontal = new Vec3(intent.x()/32767.0, 0, intent.z()/32767.0);
        if (horizontal.m_82556_() < .0001) {
            double yaw = Math.toRadians(player.m_146908_());
            horizontal = new Vec3(-Math.sin(yaw), 0, Math.cos(yaw));
        }
        horizontal = horizontal.m_82541_();
        short x = (short) Math.round(horizontal.f_82479_ * 32767);
        short z = (short) Math.round(horizontal.f_82481_ * 32767);
        if (ordinaryShield(player)) player.m_5810_();
        roll.pending = null;
        if (!roll.state.start()) return;
        roll.origin = player.m_20182_();
        roll.yaw = player.m_146908_();
        roll.sentPerfect = false;
        roll.coyoteUsed |= !ground;
        double speed = Math.min(4, distance * .475);
        if (!ground) speed = Math.min(.35, speed);
        if (player.m_20069_()) speed *= .35;
        player.m_20256_(player.m_20184_().m_82549_(horizontal.m_82490_(speed)));
        player.f_8906_.m_9829_(new ClientboundSetEntityMotionPacket(player));
        update(player, roll, DodgeNetwork.ACCEPTED, intent.sequence(), x, z);
        DodgeNetwork.showTracking(player, view(player, roll, DodgeNetwork.REMOTE, intent.sequence(), x, z));
        Iterator<LateHit> iterator = LATE.values().iterator();
        while (iterator.hasNext()) {
            var hit = iterator.next();
            if (hit.target() == player && tick <= hit.due() && hit.valid()) {
                iterator.remove();
                perfect(player, roll);
            }
        }
    }

    private static DodgeNetwork.View view(ServerPlayer player, PlayerRoll roll, int kind, int seq, short x, short z) {
        var state = roll.state;
        return new DodgeNetwork.View(kind, player.m_19879_(), roll.session, seq, now(player), state.charges(),
                state.limit(), state.progress(), state.recharge(), state.remaining(), state.actionRemaining(), x, z);
    }

    private static void update(ServerPlayer player, PlayerRoll roll, int kind, int seq, short x, short z) {
        DodgeNetwork.send(player, view(player, roll, kind, seq, x, z));
    }

    @SubscribeEvent
    public void tick(TickEvent.PlayerTickEvent event) {
        if (!active || event.phase != TickEvent.Phase.START || !(event.player instanceof ServerPlayer p)
                || p instanceof FakePlayer || !DodgeNetwork.present(p)) return;
        var roll = state(p);
        int tick = now(p);
        boolean ground = grounded(p);
        boolean changed = step(p, roll, ground, tick);
        if (roll.followUp != null && !roll.state.acting()) {
            var follow = roll.followUp;
            roll.followUp = null;
            if (tick <= follow.expires() && live(p) && p.m_9236_() == follow.level()
                    && p.m_150109_().f_35977_ == follow.slot()
                    && net.minecraft.world.item.ItemStack.m_41728_(follow.item(), p.m_21205_()))
                follow.action().run();
        }
        attempt(p, roll, ground, tick);
        if (changed || tick % 10 == 0) {
            persist(p, roll);
            update(p, roll, DodgeNetwork.SYNC, 0, (short) 0, (short) 0);
        }
    }

    @SubscribeEvent
    public void jump(LivingEvent.LivingJumpEvent event) {
        if (active && event.getEntity() instanceof ServerPlayer player && PLAYERS.containsKey(player))
            PLAYERS.get(player).leftByJump = true;
    }

    public static boolean unlockOrBlock(ServerPlayer player) {
        var roll = active ? PLAYERS.get(player) : null;
        if (roll == null) return false;
        roll.state.advance(now(player));
        if (roll.state.acting()) return true;
        roll.state.releaseTail();
        return false;
    }

    public static boolean bufferFollowUp(ServerPlayer player, Runnable action) {
        if (!unlockOrBlock(player)) {
            var roll = PLAYERS.get(player);
            if (roll != null) roll.followUp = null;
            return false;
        }
        var roll = PLAYERS.get(player);
        if (roll.state.followUpOpen() && live(player) && roll.followUp == null)
            roll.followUp = new FollowUp(action, player.m_9236_(), player.m_150109_().f_35977_,
                    player.m_21205_().m_41777_(), (long)now(player)+roll.state.actionRemaining()+1);
        return true;
    }

    @SubscribeEvent(priority = EventPriority.HIGHEST)
    public void attack(AttackEntityEvent event) {
        if (!(event.getEntity() instanceof ServerPlayer p)) return;
        var target = event.getTarget();
        if (bufferFollowUp(p, () -> {
            if (target.m_6084_() && target.m_9236_() == p.m_9236_()
                    && p.canReach(target, 0) && p.m_142582_(target)) p.m_5706_(target);
        })) event.setCanceled(true);
    }

    @SubscribeEvent(priority = EventPriority.HIGHEST)
    public void use(PlayerInteractEvent.RightClickItem event) {
        if (event.getEntity() instanceof ServerPlayer p && unlockOrBlock(p)) event.setCanceled(true);
    }

    @SubscribeEvent(priority = EventPriority.HIGHEST)
    public void blockUse(PlayerInteractEvent.RightClickBlock event) {
        if (event.getEntity() instanceof ServerPlayer p && unlockOrBlock(p)) event.setCanceled(true);
    }

    public static boolean hostile(DamageSource source, ServerPlayer defender) {
        if (!(source.m_7639_() instanceof Mob mob) || !(mob instanceof Enemy || mob.m_5448_() == defender)
                || !mob.m_6084_() || mob.m_7307_(defender) || mob.m_9236_() != defender.m_9236_()) return false;
        return source.m_276093_(MOB_ATTACK) && source.m_7640_() == mob
                || source.m_276093_(ARROW) && source.m_7640_() instanceof AbstractArrow arrow && arrow.m_19749_() == mob;
    }

    @SubscribeEvent(priority = EventPriority.HIGH)
    public void incoming(LivingAttackEvent event) {
        if (!active || !(event.getEntity() instanceof ServerPlayer player) || !live(player)) return;
        var roll = PLAYERS.get(player);
        if (roll == null) return;
        roll.state.advance(now(player));
        if (roll.state.guarded() && Float.isFinite(event.getAmount()) && event.getAmount() > 0
                && hostile(event.getSource(), player)) {
            event.setCanceled(true);
            perfect(player, roll);
        } else if (event.getAmount() > 0 && !grounded(player)) {
            roll.leftByJump = true;
        }
    }

    private static void perfect(ServerPlayer player, PlayerRoll roll) {
        if (roll.sentPerfect) return;
        roll.sentPerfect = true;
        CombatCues.dodge(player, roll.origin, roll.yaw);
    }

    public static boolean melee(Object goal, PathfinderMob attacker, Entity target, double reach) {
        if (active && goal.getClass() == ZombieAttackGoal.class && attacker.getClass() == Zombie.class
                && ZOMBIE.equals(ForgeRegistries.ENTITY_TYPES.getKey(attacker.m_6095_())) && target instanceof ServerPlayer player
                && live(player) && !player.m_6117_() && !attacker.m_6060_() && attacker.m_21205_().m_41619_()
                && LATE.size() < 512 && !LATE.containsKey(attacker)) {
            var roll = state(player);
            int tick = now(player);
            boolean ground = grounded(player);
            step(player, roll, ground, tick);
            if (!roll.state.guarded() && ready(player, roll, ground, tick)) {
                LATE.put(attacker, new LateHit(attacker, player, (long) tick + 2, reach));
                return false;
            }
        }
        return attacker.m_7327_(target);
    }

    @SubscribeEvent
    public void settle(TickEvent.ServerTickEvent event) {
        if (!active || event.phase != TickEvent.Phase.END) return;
        long tick = event.getServer().m_129921_();
        var iterator = LATE.values().iterator();
        while (iterator.hasNext()) {
            var pending = iterator.next();
            if (pending.due() > tick) continue;
            iterator.remove();
            if (pending.valid()) pending.mob().m_7327_(pending.target());
        }
    }
}
