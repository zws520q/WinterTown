package town.winter.combatfx.client;

import com.mojang.blaze3d.platform.GlStateManager;
import com.mojang.blaze3d.platform.InputConstants;
import com.mojang.blaze3d.systems.RenderSystem;
import java.util.ArrayDeque;
import java.util.Comparator;
import java.util.Deque;
import java.util.HashMap;
import java.util.Map;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.ParticleStatus;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.client.resources.sounds.SoundInstance;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.RegisterKeyMappingsEvent;
import net.minecraftforge.client.event.RenderLevelStageEvent;
import net.minecraftforge.client.event.ViewportEvent;
import net.minecraftforge.client.event.sound.PlaySoundEvent;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import org.joml.Vector3f;
import town.winter.combatfx.CombatFx;
import town.winter.combatfx.CueNetwork;
import town.winter.combatfx.server.CombatCueState;

import static town.winter.combatfx.CueNetwork.*;

@Mod.EventBusSubscriber(modid = CombatFx.ID, value = Dist.CLIENT)
public final class CueClient {
    private record Playback(SimpleSoundInstance sound, long start, int priority, boolean remote, boolean hit) {}
    private record Text(Component message, int color, long born) {}
    private record Shadow(Vec3 pos, int yaw, int pose, long at, boolean remote) {}
    private record Spark(Vec3 pos, double yaw, long at, boolean remote) {}
    private static final Map<Integer, Shadow> SHADOWS = new HashMap<>();
    private static final Deque<Spark> SPARKS = new ArrayDeque<>();
    private static final Deque<Playback> PLAYING = new ArrayDeque<>();
    private static final Deque<Long> ONSETS = new ArrayDeque<>();
    private static final long[] LAST = new long[7];
    private static final boolean[] ALT = new boolean[3];
    private static final DustParticleOptions DODGE_DUST =
            new DustParticleOptions(new Vector3f(.69f, .81f, .88f), .72f);
    private static final int DODGE_FLASH_MS = 150;
    private static final ResourceLocation VICTORY_FONT = new ResourceLocation("wintertown", "fx");
    private static final ResourceLocation VICTORY_TEXT = new ResourceLocation(CombatFx.ID, "textures/gui/victory.png");
    private static final ResourceLocation VICTORY_FOG = new ResourceLocation(CombatFx.ID, "textures/gui/victory_fog.png");
    private static final int VICTORY_CANVAS_WIDTH = 1920;
    private static final int VICTORY_CANVAS_HEIGHT = 1080;
    private static final int VICTORY_TEXT_LEFT = 346;
    private static final int VICTORY_TEXT_TOP = 191;
    private static final int VICTORY_TEXT_WIDTH = 1228;
    private static final int VICTORY_TEXT_HEIGHT = 311;
    private static final KeyMapping COMBO_KEY = new KeyMapping("key.wintertown_combatfx.combo",
            InputConstants.f_84822_.m_84873_(), "key.categories.wintertown_combatfx");
    private static Object world;
    private static long token;
    private static boolean hasSequence;
    private static int sequence;
    private static int clock;
    private static int mode;
    private static int vital;
    private static int vitalAt;
    private static int heartCount;
    private static long nextHeart;
    private static long parry;
    private static int parrySign = 1;
    private static long fov;
    private static double fovPower;
    private static long dodgeFlash;
    private static long victory;
    private static long tell;
    private static long oldTitleUntil;
    private static long oldSoundUntil;
    private static int oldSoundRoute;
    private static Text defense;
    private static Text impact;

    private CueClient() {}

    static void initialize() { CueNetwork.onClient(CueClient::receive); }
    private static long now() { return System.nanoTime()/1_000_000; }
    private static Minecraft game() { return Minecraft.m_91087_(); }
    private static boolean reduced() { return ClientEffects.motionReduced(); }

    @Mod.EventBusSubscriber(modid = CombatFx.ID, value = Dist.CLIENT, bus = Mod.EventBusSubscriber.Bus.MOD)
    public static final class Keys {
        @SubscribeEvent public static void register(RegisterKeyMappingsEvent event) { event.register(COMBO_KEY); }
    }

    private static boolean available() {
        var mc = game();
        return mc.f_91073_ != null && mc.f_91074_ != null && mc.f_91080_ == null && !mc.m_91104_()
                && mc.m_91396_();
    }

    private static boolean visible() { return available() && !game().f_91066_.f_92062_; }

    private static void clearEffects() {
        SHADOWS.clear();
        SPARKS.clear();
        var sounds = game().m_91106_();
        PLAYING.forEach(item -> sounds.m_120399_(item.sound()));
        PLAYING.clear();
        defense = impact = null;
        parry = fov = dodgeFlash = victory = tell = oldTitleUntil = oldSoundUntil = 0;
        vital = heartCount = 0;
    }

    private static void prepareWorld() {
        var mc = game();
        if (world == mc.f_91073_) return;
        clearEffects();
        world = mc.f_91073_;
        token = world == null ? 0 : CueNetwork.dimension(mc.f_91073_.m_46472_().m_135782_());
        hasSequence = false;
        mode = 0;
        ONSETS.clear();
        java.util.Arrays.fill(LAST, 0);
    }

    private static ResourceLocation sound(String key) { return new ResourceLocation("wintertown", "fx." + key); }
    private static boolean hasSound(String key) { return game().m_91106_().m_120384_(sound(key)) != null; }

    private static void play(String name, String alternate, int kind, float volume, float pitch, long gap,
                             int priority, Vec3 pos, int radius) {
        if (!ClientOptions.SOUNDS.get() || ClientOptions.GAIN.get() == 0) return;
        boolean remote = pos != null;
        long time = now();
        if (time - LAST[kind] < gap) return;
        var manager = game().m_91106_();
        PLAYING.removeIf(item -> time - item.start() > 100 && !manager.m_120403_(item.sound()));
        ONSETS.removeIf(start -> time - start >= 1000);
        if (ONSETS.size() >= (priority >= 5 ? 12 : 10)
                || remote && PLAYING.stream().anyMatch(Playback::remote)
                || kind == HIT && PLAYING.stream().filter(Playback::hit).count() >= 2) return;
        String cueName = name;
        if (!hasSound(cueName)) {
            if (alternate == null || !hasSound(alternate)) return;
            cueName = alternate;
        }
        if (remote) {
            double fade = Math.max(0, 1-Math.sqrt(game().f_91074_.m_20182_().m_82557_(pos))/radius);
            volume *= (float)(.4 * fade * fade);
        }
        if (volume <= 0) return;
        if (PLAYING.size() >= 4) {
            var least = PLAYING.stream().min(Comparator.comparingInt(Playback::priority)).orElseThrow();
            if (least.priority() >= priority) return;
            manager.m_120399_(least.sound());
            PLAYING.remove(least);
        }
        Vec3 origin = pos == null ? Vec3.f_82478_ : pos;
        var instance = new SimpleSoundInstance(sound(cueName), kind == VICTORY || kind == TELL
                ? SoundSource.HOSTILE : SoundSource.PLAYERS, (float)(volume * ClientOptions.GAIN.get()),
                pitch, SoundInstance.m_235150_(), false, 0, SoundInstance.Attenuation.NONE,
                origin.f_82479_, origin.f_82480_, origin.f_82481_, !remote);
        manager.m_120367_(instance);
        PLAYING.addLast(new Playback(instance, time, priority, remote, kind == HIT));
        ONSETS.addLast(time);
        LAST[kind] = time;
    }

    private static void pair(String name, int group, int kind, float volume, float pitch, long gap,
                             int priority, Vec3 pos, int radius) {
        String one = name+(ALT[group] ? "_a" : "_b");
        String two = name+(ALT[group] ? "_b" : "_a");
        long before = LAST[kind];
        play(one, two, kind, volume, pitch, gap, priority, pos, radius);
        if (before != LAST[kind]) ALT[group] = !ALT[group];
    }

    private static void receive(CueNetwork.Cue cue) {
        prepareWorld();
        if (world == null || cue.dimension() != token || hasSequence && cue.sequence() - sequence <= 0) return;
        if (cue.kind() != MODE && !hasSequence) return;
        hasSequence = true;
        sequence = cue.sequence();
        if (cue.kind() == MODE) {
            mode = cue.flags();
            clearEffects();
            return;
        }
        if (cue.kind() == VITAL && cue.detail() == 0) { vital = 0; heartCount = 0; return; }
        int age = (int) game().f_91073_.m_46467_() - cue.tick();
        if (age < -8 || age > (cue.kind() == VICTORY ? 40 : cue.kind() == TELL ? 6 : 8)) return;
        if (!available()) return;
        var mc = game();
        Entity subject = mc.f_91073_.m_6815_(cue.subject());
        boolean remote = (cue.flags() & REMOTE) != 0;
        if (remote && (!ClientOptions.REMOTE.get() || subject == null) || !remote && subject != mc.f_91074_) return;
        int flags = cue.flags() & mode;
        boolean visual = (flags & VISUAL) != 0 && visible();
        boolean audio = (flags & SOUND) != 0;
        long time = now();
        switch (cue.kind()) {
            case DODGE -> {
                if (!ClientOptions.DODGE.get()) return;
                BlockPos block = BlockPos.m_122022_(cue.pos());
                Vec3 origin = new Vec3(block.m_123341_()+cue.x()/256., block.m_123342_()+cue.y()/256.,
                        block.m_123343_()+cue.z()/256.);
                if (subject.m_20182_().m_82557_(origin) > 64
                        || !mc.f_91073_.m_6857_().m_61937_(block)) return;
                if (remote && visual && !reduced() && ClientOptions.AFTERIMAGE.get()) {
                    if (SHADOWS.size() >= 6 && !SHADOWS.containsKey(cue.subject())) {
                        var far = SHADOWS.entrySet().stream().filter(item -> item.getValue().remote())
                                .max(Comparator.comparingDouble(item -> item.getValue().pos().m_82557_(mc.f_91074_.m_20182_())));
                        far.ifPresent(item -> SHADOWS.remove(item.getKey()));
                    }
                    if (SHADOWS.size() < 6 || SHADOWS.containsKey(cue.subject()))
                        SHADOWS.put(cue.subject(), new Shadow(origin, cue.yaw(), cue.detail(), time, remote));
                }
                if (!remote && visual) {
                    if (!reduced()) {
                        dodgeFlash = time;
                        if (ClientOptions.DODGE_FOV.get()) pulseFov(time, .55);
                    }
                    dodgeParticles(subject, origin, cue.yaw());
                }
                if (audio) {
                    if (remote) pair("dodge_jade", 0, DODGE, .52f, 1, 350, 1, origin, 24);
                    else play("dodge_wind", null, DODGE, .52f, 1, 350, 6, null, 0);
                }
            }
            case PARRY -> {
                if (!ClientOptions.PARRY.get()) return;
                if (!remote && visual) {
                    defense = new Text(Component.m_237115_("hud.wintertown.perfect_parry"), 0xF1D9A4, time);
                    parry = time;
                    parrySign = ((cue.detail()-cue.yaw()+128)&255) >= 128 ? 1 : -1;
                }
                if (visual && !reduced() && ClientOptions.SPARKS.get() && SPARKS.size() < 4)
                    SPARKS.addLast(new Spark(subject.m_20182_(), cue.yaw()*Math.PI/128, time, remote));
                if (audio) pair("parry_iron", 1, PARRY, .49f, 1, 350, remote ? 1 : 6,
                        remote ? subject.m_20182_() : null, 16);
            }
            case HIT -> {
                boolean confirmedCritical = (cue.flags() & CRITICAL) != 0;
                boolean critical = confirmedCritical && ClientOptions.CRITICAL.get();
                if (!critical && !ClientOptions.COMBO.get()) return;
                int n = ClientOptions.COMBO.get() ? cue.detail() : 1;
                if (visual && (critical || n > 1)) {
                    var message = n == 1 ? Component.m_237115_("hud.wintertown.crit")
                            : Component.m_237110_(critical ? "hud.wintertown.crit_combo" : "hud.wintertown.combo",
                                    n == 999 ? "999+" : n);
                    impact = new Text(message, critical ? 0xEAD3A0 : 0xC4D9D3, time);
                }
                if (critical && visual) pulseFov(time, .28);
                if (audio && !confirmedCritical) pair("hit_lacquer", 2, HIT, .27f, CombatCueState.pitch(n), 100, 2, null, 0);
            }
            case VICTORY -> {
                if (!ClientOptions.VICTORY.get() || !hasSound("victory_bell")) return;
                if (cue.x() == 1) {
                    oldTitleUntil = time + 500;
                    if (visual && time-victory >= 2200) victory = time;
                } else {
                    oldSoundUntil = time + 500;
                    oldSoundRoute = cue.x();
                    if (audio) play("victory_bell", null, VICTORY, .56f, 1, 2200, 5, null, 0);
                }
            }
            case VITAL -> {
                if (!ClientOptions.PERIL.get()) return;
                if (vital == 0) { heartCount = 0; nextHeart = 0; }
                vital = cue.detail();
                vitalAt = clock;
            }
            case TELL -> {
                if (!ClientOptions.PERIL.get()) return;
                if (visual) tell = time;
                nextHeart = Math.max(nextHeart, time+800);
                if (audio) play("peril_charge", null, TELL, .43f, 1, 1200, 7, null, 0);
            }
            default -> { }
        }
    }

    private static void pulseFov(long time, double power) {
        if (time - fov >= 300 && !reduced() && ClientOptions.FOV.get()) { fov = time; fovPower = power; }
    }

    private static void dodgeParticles(Entity subject, Vec3 origin, int yaw) {
        var mc = game();
        ParticleStatus setting = mc.f_91066_.m_231929_().m_231551_();
        if (setting == ParticleStatus.MINIMAL) return;
        boolean reduced = reduced();
        int count = reduced || setting == ParticleStatus.DECREASED ? 4 : 8;
        Vec3 position = subject.m_20182_();
        Vec3 travel = position.m_82546_(origin);
        Vec3 direction = new Vec3(travel.f_82479_, 0, travel.f_82481_);
        if (direction.m_82556_() < .01) {
            double angle = yaw * Math.PI / 128;
            direction = new Vec3(-Math.sin(angle), 0, Math.cos(angle));
        }
        direction = direction.m_82541_();
        Vec3 eye = mc.f_91063_.m_109153_().m_90583_();
        for (int i = 0; i < count; i++) {
            double angle = Math.toRadians(23 + 62.0 * i / (count - 1));
            double dx = direction.f_82481_*Math.cos(angle) - direction.f_82479_*Math.sin(angle);
            double dz = -direction.f_82479_*Math.cos(angle) - direction.f_82481_*Math.sin(angle);
            Vec3 pos = position.m_82520_(dx*(.38 + i*.035), .12 + (i%3)*.06, dz*(.38 + i*.035));
            if (eye.m_82557_(pos) < .8*.8) continue;
            double speed = reduced ? .025 : .055;
            mc.f_91073_.m_7106_(DODGE_DUST, pos.f_82479_, pos.f_82480_, pos.f_82481_,
                    dx*speed, .014, dz*speed);
        }
    }

    public static boolean consumeTitle(Component title) {
        if (title == null || !title.getString().equals("\ue003")
                || !title.m_7383_().m_131192_().equals(VICTORY_FONT)) return false;
        long time = now();
        if (time <= oldTitleUntil) {
            oldTitleUntil = 0;
            return true;
        }
        if (!visible() || !ClientOptions.VICTORY.get() || !ClientOptions.PROMPTS.get()) return false;
        if (time-victory >= 2200) victory = time;
        return true;
    }

    @SubscribeEvent
    public static void legacySound(PlaySoundEvent event) {
        if (now() > oldSoundUntil || event.getSound() == null) return;
        var id = event.getSound().m_7904_();
        if (id.equals(sound(oldSoundRoute == 2 ? "boss_slain" : "zenith"))) {
            oldSoundUntil = 0;
            event.setSound(null);
        }
    }

    @SubscribeEvent
    public static void tick(TickEvent.ClientTickEvent event) {
        if (event.phase != TickEvent.Phase.END) return;
        ++clock;
        prepareWorld();
        if (!available()) { clearEffects(); return; }
        if (COMBO_KEY.m_90859_()) {
            ClientOptions.COMBO.set(!ClientOptions.COMBO.get());
            ClientOptions.SPEC.save();
            impact = null;
            PLAYING.removeIf(item -> {
                if (item.hit()) game().m_91106_().m_120399_(item.sound());
                return item.hit();
            });
        }
        if (vital == 0 || clock - vitalAt > 60
                || game().f_91074_.m_21223_() / Math.max(1, game().f_91074_.m_21233_()) >= .32) {
            vital = 0;
            return;
        }
        long now = now();
        if (heartCount < 3 && nextHeart <= now && (mode & SOUND) != 0 && ClientOptions.PERIL.get()) {
            play("peril_heart", null, VITAL, vital == 2 ? .33f : .28f, 1, 1100, 3, null, 0);
            nextHeart = now + (vital == 2 ? 1200 : 1800);
            ++heartCount;
        }
    }

    static double parryWave(long time) {
        if (!visible() || reduced() || time-parry >= 90) return 0;
        double u = (time-parry)/90.0;
        return parrySign*.16*Math.sin(2*Math.PI*u)*(1-u)*(1-u);
    }

    @SubscribeEvent
    public static void camera(ViewportEvent.ComputeFov event) {
        long time = now();
        if (!visible() || reduced() || !ClientOptions.FOV.get() || !event.usedConfiguredFov()
                || time-fov >= 90 || game().f_91074_.m_6117_() || ClientEffects.replacesNativeRescue()) return;
        double elapsed = time-fov;
        double envelope = elapsed < 20 ? smooth(elapsed/20) : 1-smooth((elapsed-20)/70);
        event.setFOV(event.getFOV() + fovPower*envelope*ClientOptions.SHAKE.get().scale);
    }

    static void render(GuiGraphics gui, HudLayout layout) {
        if (!visible()) return;
        int w = gui.m_280182_(), h = gui.m_280206_(), c = (w+1)/2;
        int safeTop = layout.top;
        long now = now();
        if (ClientOptions.EDGE.get() && !reduced()) {
            renderDodgeFlash(gui, w, h, now - dodgeFlash);
        }
        if (vital != 0 && now-tell >= 800 && ClientOptions.EDGE.get()) {
            int size = Math.min(10, (int)(w*.024));
            int opacity = vital == 2 ? 21 : 13;
            double u = (now-LAST[VITAL])/240.;
            double peak = u < 1 && !reduced() ? (1-u)*(1-u) : 0;
            for (int i=0; i<size; i++) {
                int color = color(0xBB7865, (7+(opacity-7)*peak)*(1-i/(double)size)*(1-i/(double)size)/255);
                gui.m_280509_(i, safeTop, i+1, h-48, color);
                gui.m_280509_(w-1-i, safeTop, w-i, h-48, color);
            }
        }
        if (now-tell < 420 && ClientOptions.EDGE.get()) {
            gui.m_280509_(c-w*22/100, 0, c+w*22/100, Math.min(6, safeTop),
                    color(0xE3AE6F, (26.0/255)*(1-smooth((now-tell-250)/170.))));
        }
        if (!ClientOptions.PROMPTS.get()) return;
        if (defense != null && now-defense.born() < 560) {
            int width = game().f_91062_.m_92852_(defense.message())+6;
            var box = layout.above(Math.round(.40f*h)-5,width,11);
            if (box != null) drawText(gui, defense, box.center(), box.y(), 560, 184, now);
        }
        if (impact != null && now-impact.born() < 600) {
            int width = game().f_91062_.m_92852_(impact.message())+5;
            var box = layout.claim(new HudLayout.Box(c+26,h/2-6,width,11),2);
            if (box == null) box = layout.claim(new HudLayout.Box(c-26-width,h/2-6,width,11),2);
            if (box != null) drawText(gui, impact, box.center(), box.y(), 600, 172, now);
        }
    }

    private static void renderDodgeFlash(GuiGraphics gui, int width, int height, long age) {
        if (age < 0 || age >= DODGE_FLASH_MS || width < 8 || height < 60) return;
        double opacity = .13 * smooth(age/18.) * (1-smooth((age-18.)/(DODGE_FLASH_MS-18)));
        int top = Math.round(height*.52f);
        int bottom = Math.round(height*.88f);
        int stride = Math.max(1, (bottom-top)/24);
        for (int y = top; y < bottom; y += stride) {
            int next = Math.min(y+stride, bottom);
            double v = ((y+next)*.5 - top)/(bottom-top);
            double fade = smooth(Math.min(v, 1-v)/.30);
            for (int x = 0; x < 3; x++) {
                int rgb = color(0xDCEFFA, opacity*fade*(3-x)/3.);
                gui.m_280509_(x, y, x+1, next, rgb);
                gui.m_280509_(width-x-1, y, width-x, next, rgb);
            }
        }
    }

    static void victory(GuiGraphics gui, HudLayout layout) {
        long age = now()-victory;
        if (!visible() || !ClientOptions.PROMPTS.get() || age < 0 || age >= 2020) return;
        float scale = Math.min((float) layout.width / VICTORY_CANVAS_WIDTH,
                layout.height * .40f / VICTORY_TEXT_HEIGHT);
        int glyphWidth = Math.round(VICTORY_TEXT_WIDTH * scale);
        int glyphHeight = Math.round(VICTORY_TEXT_HEIGHT * scale);
        var box = layout.nearScaled(Math.round(layout.height * .32f), glyphWidth, glyphHeight);
        if (box == null) return;
        scale *= (float) box.width() / glyphWidth;
        double a = reduced() ? 1 : smooth(age/160.)*(1-smooth((age-1460)/560.));
        int glyphY = box.y();
        int fogY = glyphY - Math.round(VICTORY_TEXT_TOP * scale);
        int fogWidth = Math.round(VICTORY_CANVAS_WIDTH * scale);
        int fogHeight = Math.round(VICTORY_CANVAS_HEIGHT * scale);
        int fogLeft = (layout.width - fogWidth) / 2;
        int fogRight = fogLeft + fogWidth;
        int glyphX = fogLeft + Math.round(VICTORY_TEXT_LEFT * scale);
        RenderSystem.enableBlend();
        RenderSystem.blendFuncSeparate(GlStateManager.SourceFactor.SRC_ALPHA,
                GlStateManager.DestFactor.ONE_MINUS_SRC_ALPHA, GlStateManager.SourceFactor.ONE,
                GlStateManager.DestFactor.ONE_MINUS_SRC_ALPHA);
        try {
            gui.m_280246_(1, 1, 1, (float) a);
            // On very wide screens extend the outer fog columns while keeping the shadow aligned with the letters.
            if (fogLeft > 0) {
                gui.m_280411_(VICTORY_FOG, 0, fogY, fogLeft, fogHeight,
                        0, 0, 1, VICTORY_CANVAS_HEIGHT, VICTORY_CANVAS_WIDTH, VICTORY_CANVAS_HEIGHT);
            }
            gui.m_280411_(VICTORY_FOG, fogLeft, fogY, fogWidth, fogHeight,
                    0, 0, VICTORY_CANVAS_WIDTH, VICTORY_CANVAS_HEIGHT, VICTORY_CANVAS_WIDTH, VICTORY_CANVAS_HEIGHT);
            if (fogRight < layout.width) {
                gui.m_280411_(VICTORY_FOG, fogRight, fogY, layout.width - fogRight, fogHeight,
                        VICTORY_CANVAS_WIDTH - 1, 0, 1, VICTORY_CANVAS_HEIGHT,
                        VICTORY_CANVAS_WIDTH, VICTORY_CANVAS_HEIGHT);
            }
            gui.m_280411_(VICTORY_TEXT, glyphX, glyphY, box.width(), box.height(),
                    0, 0, VICTORY_TEXT_WIDTH, VICTORY_TEXT_HEIGHT, VICTORY_TEXT_WIDTH, VICTORY_TEXT_HEIGHT);
        } finally {
            gui.m_280246_(1, 1, 1, 1);
            RenderSystem.defaultBlendFunc();
            RenderSystem.disableBlend();
        }
    }

    private static double smooth(double value) {
        double t = Math.min(1, Math.max(0, value));
        return t*t*(3-2*t);
    }

    private static int color(int rgb, double alpha) { return ((int)(alpha*255) << 24) | rgb; }

    private static void drawText(GuiGraphics gui, Text text, int x, int y, int duration, int opacity, long now) {
        double age = now-text.born();
        double alpha = opacity/255.0 * smooth(age/60) * (1-smooth((age-duration+180)/180));
        if (alpha > .02) gui.m_280430_(game().f_91062_, text.message(), x, y, color(text.color(), alpha));
    }

    @SubscribeEvent
    public static void world(RenderLevelStageEvent event) {
        if (event.getStage() != RenderLevelStageEvent.Stage.AFTER_PARTICLES || !visible() || reduced()) return;
        long time = now();
        SHADOWS.values().removeIf(shadow -> time-shadow.at() >= 450);
        SPARKS.removeIf(spark -> time-spark.at() >= 140);
        if (SHADOWS.isEmpty() && SPARKS.isEmpty()) return;
        CueWorldRenderer.render(event, time, SHADOWS.values().stream().map(shadow ->
                new CueWorldRenderer.Afterimage(shadow.pos(), shadow.yaw(), shadow.pose(), shadow.at())).toList(),
                SPARKS.stream().map(spark ->
                new CueWorldRenderer.ShieldSpark(spark.pos(), spark.yaw(), spark.at(), spark.remote())).toList());
    }
}
