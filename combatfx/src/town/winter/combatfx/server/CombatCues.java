package town.winter.combatfx.server;

import java.util.ArrayDeque;
import java.util.Comparator;
import java.util.Deque;
import java.util.HashMap;
import java.util.Map;
import java.util.WeakHashMap;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientboundSetTitleTextPacket;
import net.minecraft.network.protocol.game.ClientboundSoundPacket;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.common.ToolActions;
import net.minecraftforge.entity.PartEntity;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.EntityLeaveLevelEvent;
import net.minecraftforge.event.entity.living.LivingEvent.LivingTickEvent;
import net.minecraftforge.event.entity.player.PlayerEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import town.winter.combatfx.CombatFx;
import town.winter.combatfx.CueNetwork;
import town.winter.combatfx.dodge.DodgeServer;
import town.winter.combatfx.server.scaling.BossScaling;
import twilightforest.entity.boss.Minoshroom;

import static town.winter.combatfx.CueNetwork.*;

public final class CombatCues {
    private static final ResourceLocation OLD_FONT = new ResourceLocation("wintertown", "fx");
    private static final ResourceLocation OLD_SLAIN = new ResourceLocation("wintertown", "fx.boss_slain");
    private static final ResourceLocation OLD_ZENITH = new ResourceLocation("wintertown", "fx.zenith");
    private static final ResourceKey<DamageType> PLAYER_ATTACK = damage("player_attack");
    private static final ResourceKey<DamageType> ARROW = damage("arrow");
    private static final Map<ServerPlayer, PlayerCues> PLAYERS = new WeakHashMap<>();
    private static final Map<Minoshroom, Boolean> TELLS = new WeakHashMap<>();
    private static final Map<ResourceLocation, Long> DIMENSIONS = new HashMap<>();

    private static final class Attack {
        final Entity victim;
        boolean critical;
        Attack(Entity victim) { this.victim = victim; }
    }

    private static final class PlayerCues {
        final Deque<Attack> attacks = new ArrayDeque<>();
        final CombatCueState state = new CombatCueState();
        final Map<AbstractArrow, Boolean> arrows = new WeakHashMap<>();
        final Deque<Integer> sent = new ArrayDeque<>();
        final Deque<Integer> hits = new ArrayDeque<>();
        int perTick;
        int sendTick = Integer.MIN_VALUE / 2;
        int lastDefense = Integer.MIN_VALUE / 2;
        int lastVital = Integer.MIN_VALUE / 2;
        int lastVictory = Integer.MIN_VALUE / 2;
        int victorySeq;
        int vital;
        int media = -1;
        int sequence;
        int hitTick = Integer.MIN_VALUE / 2;
        boolean critical;
        ItemStack shield;
        int raised;
    }

    private static ResourceKey<DamageType> damage(String id) {
        return ResourceKey.m_135785_(Registries.f_268580_, new ResourceLocation("minecraft", id));
    }

    private static PlayerCues state(ServerPlayer p) { return PLAYERS.computeIfAbsent(p, unused -> new PlayerCues()); }
    private static int tick(ServerPlayer player) { return (int) player.m_9236_().m_46467_(); }

    private static int mode(ServerPlayer player) {
        if (player.m_19880_().contains("wt_mute")) return 0;
        return player.m_19880_().contains("wt_quiet") ? SOUND : SOUND | VISUAL;
    }

    private static void emit(ServerPlayer player, int kind, int flags, int subject, long pos,
                             int x, int y, int z, int yaw, int detail, int aux) {
        if (!CueNetwork.present(player)) return;
        var state = state(player);
        int tick = tick(player);
        int channel = mode(player);
        if (kind != MODE && kind != VITAL && channel == 0) return;
        if (kind != MODE && !(kind == VITAL && detail == 0)) {
            if (state.sendTick != tick) { state.sendTick = tick; state.perTick = 0; }
            state.sent.removeIf(time -> tick - time >= 20);
            state.hits.removeIf(time -> tick - time >= 20);
            if (state.perTick >= 3 || state.sent.size() >= 16 || kind == HIT && state.hits.size() >= 10) return;
            ++state.perTick;
            state.sent.addLast(tick);
            if (kind == HIT) state.hits.addLast(tick);
        }
        long dim = DIMENSIONS.computeIfAbsent(player.m_9236_().m_46472_().m_135782_(), CueNetwork::dimension);
        CueNetwork.send(player, new CueNetwork.Cue(kind, (flags & channel) | (flags & (CRITICAL | REMOTE)),
                ++state.sequence, tick, dim, subject, pos, x, y, z, yaw, detail, aux));
    }

    private static void self(ServerPlayer p, int kind, int extra, int detail, int aux) {
        emit(p, kind, SOUND | VISUAL | extra, p.m_19879_(), 0, 0, 0, 0, 0, detail, aux);
    }

    private static int quantize(double p) { return Math.max(0, Math.min(255, (int)((p-Math.floor(p))*256))); }
    private static int angle(double yaw) { return ((int)Math.round(yaw * 256/360)) & 255; }

    private static void nearby(ServerPlayer player, int kind, int radius, Vec3 pos, int yaw, int detail) {
        if (player.m_20145_() || !CombatFx.version("combatroll", "1.3.3+1.20.1")) return;
        BlockPos block = BlockPos.m_274561_(pos.f_82479_, pos.f_82480_, pos.f_82481_);
        net.combatroll.fabricmc.fabric.api.networking.v1.PlayerLookup.tracking(player).stream()
                .filter(other -> other != player && other.m_9236_() == player.m_9236_() && DodgeServer.live(other)
                        && other.m_20280_(player) <= radius*radius && other.m_142582_(player))
                .sorted(Comparator.comparingDouble(other -> other.m_20280_(player))).limit(12)
                .forEach(other -> emit(other, kind, REMOTE | SOUND | VISUAL, player.m_19879_(), block.m_121878_(),
                        quantize(pos.f_82479_), quantize(pos.f_82480_), quantize(pos.f_82481_), yaw, detail, 0));
    }

    public static void dodge(ServerPlayer player, Vec3 pos, float direction) {
        StoryEvents.first(player, "combatfx:first_perfect_dodge");
        var state = state(player);
        int time = tick(player);
        if (time - state.lastDefense < 8 || !DodgeServer.live(player)) return;
        state.lastDefense = time;
        BlockPos block = BlockPos.m_274561_(pos.f_82479_, pos.f_82480_, pos.f_82481_);
        int yaw = angle(direction);
        int pose = player.m_6144_() ? 1 : 0;
        emit(player, DODGE, SOUND | VISUAL, player.m_19879_(), block.m_121878_(),
                quantize(pos.f_82479_), quantize(pos.f_82480_), quantize(pos.f_82481_), yaw, pose, 0);
        nearby(player, DODGE, 24, pos, yaw, pose);
    }

    public static void raised(ServerPlayer p) {
        if (!CueNetwork.present(p) || !p.m_6117_() || !p.m_21211_().canPerformAction(ToolActions.SHIELD_BLOCK)) return;
        var state = state(p);
        if (state.shield == p.m_21211_()) return;
        state.shield = p.m_21211_();
        state.raised = tick(p);
    }

    public static void lowered(ServerPlayer p) {
        var state = PLAYERS.get(p);
        if (state != null) state.shield = null;
    }

    public static void blocked(LivingEntity defender, DamageSource source, float amount) {
        if (!(defender instanceof ServerPlayer p) || !CueNetwork.present(p) || !DodgeServer.live(p)
                || !DodgeServer.hostile(source, p) || !Float.isFinite(amount) || amount <= 0) return;
        var state = state(p);
        int tick = tick(p);
        if (state.shield != p.m_21211_() || tick - state.raised < 0 || tick - state.raised >= 7
                || tick - state.lastDefense < 8) return;
        state.raised = Integer.MIN_VALUE / 2;
        state.lastDefense = tick;
        Vec3 position = source.m_7270_();
        int yaw = angle(p.m_146908_());
        int incoming = position == null ? yaw : angle(Math.toDegrees(Math.atan2(
                p.m_20185_() - position.f_82479_, position.f_82481_ - p.m_20189_())));
        emit(p, PARRY, SOUND | VISUAL, p.m_19879_(), 0, 0, 0, 0, yaw, incoming, 0);
        nearby(p, PARRY, 16, p.m_20182_(), yaw, incoming);
    }

    public static void attack(ServerPlayer p, Entity victim) {
        if (CueNetwork.present(p)) {
            var attacks = state(p).attacks;
            if (attacks.size() < 16) attacks.push(new Attack(victim));
        }
    }

    public static void critical(ServerPlayer p, Entity victim, boolean critical) {
        var state = PLAYERS.get(p);
        if (state != null && !state.attacks.isEmpty() && state.attacks.peek().victim == victim)
            state.attacks.peek().critical = critical;
    }

    public static void attackComplete(ServerPlayer p) {
        var state = PLAYERS.get(p);
        if (state != null && !state.attacks.isEmpty()) state.attacks.pop();
    }

    public static void settled(LivingEntity entity, DamageSource source, float before, float after) {
        if (!(source.m_7639_() instanceof ServerPlayer p) || !CueNetwork.present(p) || !DodgeServer.live(p)
                || !(entity instanceof Mob mob) || !(mob instanceof Enemy || mob.m_5448_() == p)
                || mob.m_7307_(p) || mob.m_9236_() != p.m_9236_() || !Float.isFinite(before-after) || before <= after)
            return;
        var state = state(p);
        boolean critical;
        if (source.m_276093_(PLAYER_ATTACK) && source.m_7640_() == p) {
            var attack = state.attacks.peek();
            if (attack == null) return;
            Entity victim = attack.victim instanceof PartEntity<?> part ? part.getParent() : attack.victim;
            critical = victim == entity && attack.critical;
        } else if (source.m_276093_(ARROW) && source.m_7640_() instanceof AbstractArrow arrow
                && arrow.m_19749_() == p && state.arrows.size() < 64 && !state.arrows.containsKey(arrow)) {
            state.arrows.put(arrow, true);
            critical = arrow.m_36792_();
        } else return;
        int tick = tick(p);
        state.critical = critical || state.hitTick == tick && state.critical;
        state.hitTick = tick;
    }

    public static void originalDelivery(ServerPlayer p, Packet<?> packet) {
        if (!CueNetwork.present(p) || !(p.m_9236_() instanceof ServerLevel level)
                || !level.m_7654_().m_18695_()) return;
        int route = 0;
        int mask = 0;
        if (packet instanceof ClientboundSetTitleTextPacket title) {
            var component = title.m_179399_();
            if (!component.getString().equals("\ue003") || !component.m_7383_().m_131192_().equals(OLD_FONT)) return;
            route = 1;
            mask = VISUAL;
        } else if (packet instanceof ClientboundSoundPacket sound) {
            var id = sound.m_263229_().m_203334_().m_11660_();
            if (OLD_SLAIN.equals(id)) route = 2;
            if (OLD_ZENITH.equals(id)) route = 3;
            mask = SOUND;
        }
        if (route == 0) return;
        var state = state(p);
        int tick = tick(p);
        if (tick - state.lastVictory > 2) ++state.victorySeq;
        state.lastVictory = tick;
        emit(p, VICTORY, mask, p.m_19879_(), 0, route, 0, 0, 0, state.victorySeq, mask);
    }

    @SubscribeEvent
    public void playerTick(TickEvent.PlayerTickEvent event) {
        if (event.phase != TickEvent.Phase.END || !(event.player instanceof ServerPlayer p)
                || !CueNetwork.present(p)) return;
        var state = state(p);
        int tick = tick(p);
        int media = mode(p);
        if (media != state.media) {
            state.media = media;
            self(p, MODE, 0, 0, 0);
        }
        if (!p.m_6117_() || p.m_21211_() != state.shield) state.shield = null;
        int vital = 0;
        if (DodgeServer.live(p) && media != 0) {
            vital = state.state.vital(p.m_21223_() / (double)Math.max(1, p.m_21233_()));
        } else {
            state.state.reset();
        }
        if (vital != state.vital || vital != 0 && tick - state.lastVital >= 40) {
            state.vital = vital;
            state.lastVital = tick;
            self(p, VITAL, 0, vital, 0);
        }
    }

    @SubscribeEvent
    public void endServerTick(TickEvent.ServerTickEvent event) {
        if (event.phase != TickEvent.Phase.END) return;
        PLAYERS.forEach((player, state) -> {
            if (player.m_20194_() != event.getServer()) return;
            int tick = tick(player);
            if (state.hitTick == tick && DodgeServer.live(player) && mode(player) != 0) {
                self(player, HIT, state.critical ? CRITICAL : 0, state.state.hit(tick), 0);
            }
            state.attacks.clear();
        });
    }

    @SubscribeEvent
    public void tell(LivingTickEvent event) {
        if (!CombatFx.version("twilightforest", "4.3.2508") || !(event.getEntity() instanceof Minoshroom boss)
                || !(boss.m_9236_() instanceof ServerLevel level)) return;
        boolean charging = boss.isGroundAttackCharge();
        Boolean before = TELLS.put(boss, charging);
        if (!charging || before == null || before) return;
        for (ServerPlayer player : level.m_6907_()) {
            if (DodgeServer.live(player) && BossScaling.participant(boss, player)
                    && player.m_20191_().m_82381_(boss.m_20191_().m_82377_(9, 2, 9))) {
                self(player, TELL, 0, 1, (int) level.m_46467_() & 65535);
            }
        }
    }

    @SubscribeEvent
    public void leftLevel(EntityLeaveLevelEvent event) {
        if (!(event.getLevel() instanceof ServerLevel)) return;
        if (CombatFx.version("twilightforest", "4.3.2508") && event.getEntity() instanceof Minoshroom boss) TELLS.remove(boss);
        if (event.getEntity() instanceof AbstractArrow arrow && arrow.m_19749_() instanceof ServerPlayer p) {
            var state = PLAYERS.get(p);
            if (state != null) state.arrows.remove(arrow);
        }
    }

    @SubscribeEvent public void logout(PlayerEvent.PlayerLoggedOutEvent event) { PLAYERS.remove(event.getEntity()); }
    @SubscribeEvent public void change(PlayerEvent.PlayerChangedDimensionEvent event) { PLAYERS.remove(event.getEntity()); }
}
