package town.winter.combatfx.server;

import com.google.gson.Gson;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.atomic.AtomicLong;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraftforge.registries.ForgeRegistries;
import town.winter.combatfx.CombatFx;
import town.winter.combatfx.CombatNetwork;
import town.winter.combatfx.ShieldNetwork;

public final class BossShieldEvents {
    private static final boolean AUDIT = Boolean.getBoolean("wintertown.combatfx.bossAudit");
    private static final AtomicLong SEQUENCE = new AtomicLong();
    private static final Gson JSON = new Gson();
    private static final ResourceLocation LICH = new ResourceLocation("twilightforest", "lich");
    private static final ResourceLocation IGNIS = new ResourceLocation("cataclysm", "ignis");
    private static final List<ResourceLocation> LICH_LEGACY = legacy("lich", "sample", "update", "chip", "final", "tail");
    private static final List<ResourceLocation> IGNIS_LEGACY = legacy("ignis", "sample", "update", "chip", "down");

    private BossShieldEvents() {}

    static boolean tracked(Entity boss) {
        var type = ForgeRegistries.ENTITY_TYPES.getKey(boss.m_6095_());
        return IGNIS.equals(type) || LICH.equals(type);
    }

    public static void ignisCrack(Entity boss, DamageSource source, int before, int after, int frame) {
        if (before >= 0 && after <= 3 && after == before + 1) {
            emit(boss, source, ShieldNetwork.IGNIS_CRACK, after, "Shield_Durability", before, after, "hurt", frame);
        }
    }

    public static void ignisExplosion(Entity boss, int frame, boolean shieldBroken, String animation) {
        int flag = shieldBroken ? 1 : 0;
        emit(boss, null, CombatNetwork.IGNIS, 0, "Is_Shield_Break", flag, flag, animation, frame);
    }

    public static void lichLayer(Entity boss, DamageSource source, int before, int after) {
        if (before <= 6 && after >= 0 && after == before - 1) {
            emit(boss, source, after == 0 ? CombatNetwork.LICH_BREAK : CombatNetwork.LICH_CHIP,
                    after, "ShieldStrength", before, after, "hurt", -1);
        }
    }

    private static List<ResourceLocation> legacy(String boss, String... paths) {
        return java.util.Arrays.stream(paths)
                .map(path -> new ResourceLocation("wintertown_fx", "break/" + boss + "/" + path)).toList();
    }

    private static boolean legacyActive(ServerLevel level, boolean lich) {
        var functions = level.m_7654_().m_129890_();
        return (lich ? LICH_LEGACY : IGNIS_LEGACY).stream().anyMatch(id ->
                functions.m_136118_(id).map(function -> function.m_77989_().length != 0).orElse(false));
    }

    private static void emit(Entity boss, DamageSource source, int kind, int data,
                             String field, int before, int after, String action, int frame) {
        if (!(boss.m_9236_() instanceof ServerLevel level) || !boss.m_6084_()) return;
        if (source != null && source.m_7639_() instanceof ServerPlayer player) {
            BossFeedback.recordPrecise(boss, player);
        }
        long sequence = SEQUENCE.incrementAndGet();
        var log = new LinkedHashMap<String, Object>();
        if (AUDIT) {
            log.put("seq", sequence);
            log.put("boss", boss.m_20148_().toString());
            log.put("dimension", level.m_46472_().m_135782_().toString());
            log.put("serverTick", level.m_7654_().m_129921_());
            log.put("kind", kind);
            log.put("field", field);
            log.put("before", before);
            log.put("after", after);
            log.put("action", action);
            log.put("frame", frame);
            if (source != null && source.m_7639_() != null) log.put("source", source.m_7639_().m_20148_().toString());
            audit("truth", log);
        }
        boolean lich = kind == CombatNetwork.LICH_BREAK || kind == CombatNetwork.LICH_CHIP;
        boolean legacy = legacyActive(level, lich);
        var recipients = new ArrayList<ServerPlayer>();
        var decisions = new LinkedHashMap<String, String>();
        if (!legacy) {
            long tick = level.m_46467_();
            List<ServerPlayer> players = AUDIT ? level.m_7654_().m_6846_().m_11314_() : level.m_6907_();
            for (ServerPlayer player : players) {
                String reason = BossFeedback.shieldRecipient(boss, player, tick);
                if ("ELIGIBLE".equals(reason)) {
                    if (ShieldNetwork.present(player)) {
                        recipients.add(player);
                        reason = "SEND";
                    } else reason = "NO_CHANNEL";
                }
                if (AUDIT) decisions.put(player.m_20148_().toString(), reason);
            }
        }
        if (AUDIT) {
            log.put("reason", legacy ? "LEGACY_ACTIVE" : recipients.isEmpty() ? "NO_RECIPIENT" : "SEND");
            log.put("decisions", decisions);
            audit("decision", log);
        }
        var packet = new ShieldNetwork.Feedback(sequence, kind, boss.m_19879_(), data);
        for (ServerPlayer player : recipients) {
            ShieldNetwork.send(player, packet);
            if (AUDIT) {
                log.put("recipient", player.m_20148_().toString());
                audit("send", log);
            }
            if (kind == CombatNetwork.LICH_BREAK || kind == CombatNetwork.IGNIS) {
                StoryEvents.first(player, "combatfx:first_shield_break");
            }
        }
    }

    private static void audit(String stage, Map<String, ?> payload) {
        CombatFx.LOG.info("BossShieldAudit {} {}", stage, JSON.toJson(payload));
    }
}
