package town.winter.combatfx.client;

import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.network.chat.Component;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.CustomizeGuiOverlayEvent;
import net.minecraftforge.client.event.RegisterClientCommandsEvent;
import net.minecraftforge.client.event.RenderGuiEvent;
import net.minecraftforge.client.event.ViewportEvent;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.event.lifecycle.FMLClientSetupEvent;
import town.winter.combatfx.CombatFx;
import town.winter.combatfx.CombatNetwork;
import town.winter.combatfx.FxMath;

import static town.winter.combatfx.CombatNetwork.*;

@Mod.EventBusSubscriber(modid = CombatFx.ID, value = Dist.CLIENT)
public final class ClientEffects {
    private record Motion(double yaw, double pitch, int duration, int hz, int cooldown) {}
    private record Pulse(Motion motion, long start) {}
    private record Notice(int kind, int subject, int data, long start) {}
    private record Placement(int y, boolean decoration) {}

    private static final Motion CHIP = new Motion(.12, .06, 120, 8, 150);
    private static final Motion BREAK = new Motion(.45, .22, 240, 7, 400);
    private static final Motion HEART = new Motion(.06, .03, 90, 5, 1000);
    private static final Map<Motion, Long> COOLDOWNS = new HashMap<>();
    private static final List<Pulse> PULSES = new ArrayList<>();
    private static Object world;
    private static Notice notice;
    private static Notice scalingNotice;
    private static int bossBottom;
    private static int promptBottom;
    private static java.lang.reflect.Field titleTime;
    private static boolean reduceMotion;
    private static int rescueTarget = -1;
    private static double progress;
    private static double confirmed;
    private static double phase;
    private static long lastPacket;
    private static long endTime;
    private static boolean succeeded;
    private static int endX;
    private static int endY;
    private static boolean revivalAvailable;

    private ClientEffects() {}

    @Mod.EventBusSubscriber(modid = CombatFx.ID, value = Dist.CLIENT, bus = Mod.EventBusSubscriber.Bus.MOD)
    public static final class Bootstrap {
        @SubscribeEvent
        public static void setup(FMLClientSetupEvent event) {
            event.enqueueWork(() -> {
                revivalAvailable = CombatFx.version("hardcorerevival", "20.1.19");
                reduceMotion = ReducedMotion.requested();
                try {
                    var field = net.minecraft.client.gui.Gui.class.getDeclaredField("f_93000_");
                    if (field.trySetAccessible()) titleTime = field;
                } catch (ReflectiveOperationException | RuntimeException ignored) {
                    // Access is optional. The regular safe zones still apply.
                }
                CombatNetwork.receiveOnClient(ClientEffects::receive);
                DodgeClient.initialize();
                CueClient.initialize();
            });
        }
    }

    public static boolean replacesNativeRescue() {
        return revivalAvailable && ClientOptions.RESCUE.get() && rescueTarget >= 0;
    }

    private static void reset() {
        PULSES.clear();
        COOLDOWNS.clear();
        notice = null;
        scalingNotice = null;
        rescueTarget = -1;
        endTime = 0;
        phase = 0;
    }

    private static boolean ready() {
        var game = Minecraft.m_91087_();
        if (game.f_91074_ == null || game.f_91073_ != world) {
            reset();
            world = game.f_91073_;
        }
        if (game.f_91074_ == null || game.m_91104_()) {
            PULSES.clear();
            COOLDOWNS.clear();
            return false;
        }
        return true;
    }

    private static long now() {
        return System.nanoTime() / 1_000_000;
    }

    private static void receive(CombatNetwork.Signal signal) {
        if (!ready()) return;
        long time = now();
        if (signal.kind() <= RESCUED) {
            if (revivalAvailable && ClientOptions.RESCUE.get()) updateRescue(signal, time);
            return;
        }
        if (!ClientOptions.PROMPTS.get()) return;
        if (signal.kind() == BOSS_SCALE) {
            if (signal.data() >= 2 && signal.data() <= 6) {
                scalingNotice = new Notice(signal.kind(), signal.subject(), signal.data(), time);
            }
            return;
        }
        if (notice != null && notice.subject() == signal.subject() && notice.kind() != LICH_CHIP
                && signal.kind() == LICH_CHIP && time - notice.start() < 350) return;
        notice = new Notice(signal.kind(), signal.subject(), signal.data(), time);
        pulse(signal.kind() == LICH_CHIP ? CHIP : BREAK, time);
    }

    private static void updateRescue(CombatNetwork.Signal signal, long time) {
        if (signal.kind() == RESCUE) {
            if (rescueTarget != signal.subject() || endTime != 0) {
                rescueTarget = signal.subject();
                phase = 0;
                progress = 0;
                endTime = 0;
            }
            confirmed = FxMath.clamp(signal.data() / 1000.0);
            progress = Math.max(progress, confirmed);
            lastPacket = time;
            return;
        }
        if (signal.kind() == CANCEL && rescueTarget != signal.subject()) return;
        endX = offsetX();
        endY = offsetY();
        rescueTarget = signal.subject();
        endTime = time;
        succeeded = signal.kind() == RESCUED;
        if (succeeded) progress = 1;
        PULSES.removeIf(p -> p.motion() == HEART);
    }

    private static double shakeScale() {
        return motionReduced() ? 0 : ClientOptions.SHAKE.get().scale;
    }

    static boolean motionReduced() { return reduceMotion || ClientOptions.REDUCE_MOTION.get(); }

    private static int offsetX() {
        return shakeScale() > 0 ? (int) Math.round(FxMath.amplitude(progress) * Math.sin(phase)) : 0;
    }

    private static int offsetY() {
        return shakeScale() > 0 ? (int) Math.round(.5 * FxMath.amplitude(progress) * Math.sin(phase + 1)) : 0;
    }

    private static void pulse(Motion motion, long time) {
        if (shakeScale() == 0 || time < COOLDOWNS.getOrDefault(motion, Long.MIN_VALUE)) return;
        COOLDOWNS.put(motion, time + motion.cooldown());
        PULSES.add(new Pulse(motion, time));
    }

    @SubscribeEvent
    public static void tick(TickEvent.ClientTickEvent event) {
        if (event.phase != TickEvent.Phase.END || !ready() || !replacesNativeRescue()) return;
        long time = now();
        if (endTime == 0 && time - lastPacket > 800) {
            updateRescue(new CombatNetwork.Signal(CANCEL, rescueTarget, 0), time);
        }
        if (endTime == 0) {
            progress = Math.min(Math.min(.999, confirmed + .03), progress + 1.0 / 140);
            phase += 2 * Math.PI * FxMath.frequency(progress) / 20;
            pulse(HEART, time);
        } else if (time - endTime >= (succeeded ? 700 : 200)) {
            rescueTarget = -1;
        }
    }

    @SubscribeEvent
    public static void camera(ViewportEvent.ComputeCameraAngles event) {
        if (!ready()) return;
        double scale = shakeScale();
        long time = now();
        PULSES.removeIf(pulse -> time - pulse.start() >= pulse.motion().duration());
        double yaw = 0;
        double pitch = 0;
        for (Pulse pulse : PULSES) {
            var motion = pulse.motion();
            long elapsed = time - pulse.start();
            yaw += motion.yaw() * FxMath.wave(elapsed, motion.duration(), motion.hz(), 0);
            pitch += motion.pitch() * FxMath.wave(elapsed, motion.duration(), motion.hz(), Math.PI / 2);
        }
        if (Math.abs(yaw) < .16 && rescueTarget < 0) {
            double parry = CueClient.parryWave(time);
            if (Math.abs(parry) > Math.abs(yaw)) { yaw = parry; pitch = parry*.5; }
        }
        event.setYaw(event.getYaw() + (float) Math.max(-.5, Math.min(.5, yaw * scale)));
        event.setPitch(event.getPitch() + (float) Math.max(-.25, Math.min(.25, pitch * scale)));
    }

    @SubscribeEvent
    public static void beginFrame(RenderGuiEvent.Pre event) {
        bossBottom = 0;
        promptBottom = 0;
    }

    @SubscribeEvent
    public static void bossBar(CustomizeGuiOverlayEvent.BossEventProgress event) {
        bossBottom = Math.max(bossBottom, event.getY() + 14);
    }

    @SubscribeEvent
    public static void hud(RenderGuiEvent.Post event) {
        if (!ready()) return;
        var graphics = event.getGuiGraphics();
        int w = graphics.m_280182_();
        int h = graphics.m_280206_();
        long time = now();
        if (notice != null && time - notice.start() >= 1000) notice = null;
        if (scalingNotice != null && time - scalingNotice.start() >= 1600) scalingNotice = null;
        if (ClientOptions.PROMPTS.get()) {
            if (notice != null) drawNotice(graphics, w, h, time);
            else if (scalingNotice != null) drawScalingNotice(graphics, w, h, time);
        }
        if (replacesNativeRescue()) drawRescue(graphics, w, h, time);
        if (!Minecraft.m_91087_().f_91066_.f_92062_) {
            DodgeClient.render(graphics, event.getPartialTick(), reduceMotion || ClientOptions.REDUCE_MOTION.get());
            CueClient.render(graphics, bossBottom, promptBottom, titleShowing(), replacesNativeRescue());
        }
    }

    private static boolean titleShowing() {
        if (titleTime == null) return false;
        try {
            return titleTime.getInt(Minecraft.m_91087_().f_91065_) > 0;
        } catch (IllegalAccessException unavailable) {
            titleTime = null;
            return false;
        }
    }

    private static Placement place(int y, int top, int bottom, int height, int windowHeight) {
        boolean title = titleShowing();
        int titleTop = windowHeight / 2 - 46;
        int titleBottom = windowHeight / 2 + 31;
        for (int shift : new int[] {0, 24, 48}) {
            int attempt = y - shift;
            if (attempt >= top && attempt + height <= bottom
                    && (!title || attempt + height <= titleTop || attempt >= titleBottom)) {
                return new Placement(attempt, true);
            }
        }
        int upper = title ? Math.min(bottom, titleTop) : bottom;
        if (upper - top >= 9) return new Placement(Math.max(top, Math.min(upper - 9, y)), false);
        int lower = Math.max(top, titleBottom);
        if (title && bottom - lower >= 9) return new Placement(lower, false);
        return new Placement(-1, false);
    }

    private static void drawNotice(GuiGraphics graphics, int w, int h, long time) {
        boolean chip = notice.kind() == LICH_CHIP;
        long elapsed = time - notice.start();
        double alpha = chip ? FxMath.fade(elapsed, 100, 400, 300) : FxMath.fade(elapsed, 120, 530, 350);
        if (alpha <= 0) return;
        String key = switch (notice.kind()) {
            case LICH_CHIP -> "lich_chip";
            case LICH_BREAK -> "lich_break";
            case IGNIS -> "ignis";
            case WHALE -> "whale";
            case MINISTER -> "minister";
            case GUARDIAN -> "guardian";
            case HYDRA -> "hydra";
            default -> null;
        };
        if (key == null) return;
        var position = place((int) Math.round(h * .4) - 10, safeTop(), h - 48, 20, h);
        if (position.y() < 0) return;
        if (position.decoration()) fog(graphics, w / 2, position.y(), Math.min(160, w - 8), 20,
                0x77cecd, (chip ? 36 : 54) * alpha);
        text(graphics, Component.m_237110_("combatfx." + key, notice.data()), w / 2,
                position.y() + (position.decoration() ? 6 : 0), chip ? 0xd2f2e7 : 0xe4ffff, alpha);
        promptBottom = position.y() + (position.decoration() ? 24 : 13);
    }

    private static void drawScalingNotice(GuiGraphics graphics, int w, int h, long time) {
        double alpha = FxMath.fade(time - scalingNotice.start(), 100, 1150, 350);
        var position = place((int) Math.round(h * .4) - 10, safeTop(), h - 48, 20, h);
        if (position.y() < 0 || alpha <= 0) return;
        if (position.decoration()) fog(graphics, w / 2, position.y(), Math.min(160, w - 8), 20,
                0x77cecd, 36 * alpha);
        int people = scalingNotice.data();
        var label = people == 6 ? Component.m_237115_("combatfx.boss_scale.six")
                : Component.m_237110_("combatfx.boss_scale", people);
        text(graphics, label, w / 2, position.y() + (position.decoration() ? 6 : 0), 0xd2f2e7, alpha);
        promptBottom = position.y() + (position.decoration() ? 24 : 13);
    }

    private static int safeTop() {
        return bossBottom > 0 ? bossBottom + 4 : 48;
    }

    private static void drawRescue(GuiGraphics graphics, int w, int h, long time) {
        long elapsed = endTime == 0 ? 0 : time - endTime;
        double alpha = endTime == 0 ? 1 : succeeded ? 1 - FxMath.clamp((elapsed - 450) / 250.0)
                : 1 - FxMath.clamp(elapsed / 200.0);
        if (alpha <= 0) return;
        int offsetX = endTime == 0 ? offsetX() : succeeded ? (int) Math.round(endX * FxMath.rebound(elapsed)) : 0;
        int offsetY = endTime == 0 ? offsetY() : succeeded ? (int) Math.round(endY * FxMath.rebound(elapsed)) : 0;
        int width = Math.min(120, w - 12);
        var position = place((int) Math.round(h * .58) - 12, Math.max(safeTop() + 2, promptBottom + 2), h - 50, 20, h);
        if (position.y() < 0) return;
        int center = (int) Math.round(w * .5) + offsetX;
        int y = position.y() + offsetY;
        var label = succeeded && endTime != 0 ? Component.m_237115_("combatfx.rescued")
                : Component.m_237110_("combatfx.rescue", Math.min(99, (int) (progress * 100)));
        text(graphics, label, center, y, 0xeef9e9, alpha);
        if (width < 80 || !position.decoration()) return;
        int left = center - width / 2;
        int barY = y + 12;
        fog(graphics, center, barY - 2, width + 8, 12, 0x41685a, 26 * alpha);
        rect(graphics, left, barY, left + width, barY + 8, 0x122b24, 100 * alpha);
        rect(graphics, left, barY, left + width, barY + 1, 0xc4ebd3, 145 * alpha);
        rect(graphics, left, barY + 7, left + width, barY + 8, 0xc4ebd3, 145 * alpha);
        rect(graphics, left, barY + 1, left + 1, barY + 7, 0xc4ebd3, 145 * alpha);
        rect(graphics, left + width - 1, barY + 1, left + width, barY + 7, 0xc4ebd3, 145 * alpha);
        for (int corner : new int[] {left, left + width - 2}) {
            rect(graphics, corner, barY, corner + 2, barY + 2, 0xc4ebd3, 145 * alpha);
            rect(graphics, corner, barY + 6, corner + 2, barY + 8, 0xc4ebd3, 145 * alpha);
        }
        int color = FxMath.rescueColor(progress);
        if (succeeded && endTime != 0 && elapsed < 140) {
            double flash = 1 - elapsed / 140.0;
            color = brighten(color, 1 + .4 * flash * flash);
        }
        rect(graphics, left + 2, barY + 2, left + 2 + (int) Math.round((width - 4) * progress),
                barY + 6, color, 230 * alpha);
    }

    private static int brighten(int color, double strength) {
        int result = 0;
        for (int bit = 0; bit <= 16; bit += 8) {
            result |= Math.min(255, (int) Math.round((color >> bit & 255) * strength)) << bit;
        }
        return result;
    }

    private static void fog(GuiGraphics graphics, int center, int y, int width, int height, int rgb, double alpha) {
        if (width < 16) return;
        int left = center - width / 2;
        int right = left + width;
        int step = Math.min(4, width / 16);
        rect(graphics, left + 8 * step, y, right - 8 * step, y + height, rgb, alpha);
        for (int i = 0; i < 8; i++) {
            double strength = (i + 1) / 8.0;
            int inset = 2 * (7 - i) / 7;
            rect(graphics, left + i * step, y + inset, left + (i + 1) * step, y + height - inset,
                    rgb, alpha * strength);
            rect(graphics, right - (i + 1) * step, y + inset, right - i * step, y + height - inset,
                    rgb, alpha * strength);
        }
    }

    private static void rect(GuiGraphics graphics, int x1, int y1, int x2, int y2, int color, double alpha) {
        if (x1 < x2 && y1 < y2 && alpha >= 1) {
            graphics.m_280509_(x1, y1, x2, y2, ((int) Math.round(alpha) << 24) | color);
        }
    }

    private static void text(GuiGraphics graphics, Component text, int center, int y, int color, double alpha) {
        if (alpha * 255 < 5) return;
        var font = Minecraft.m_91087_().f_91062_;
        int x = center - font.m_92852_(text) / 2;
        if (150 * alpha >= 4) {
            graphics.m_280614_(font, text, x + 1, y + 1, (int) (150 * alpha) << 24 | 0x143026, false);
        }
        graphics.m_280614_(font, text, x, y, (int) (255 * alpha) << 24 | color, false);
    }

    @SubscribeEvent
    public static void command(RegisterClientCommandsEvent event) {
        var root = LiteralArgumentBuilder.<CommandSourceStack>literal("combatfx");
        var shake = LiteralArgumentBuilder.<CommandSourceStack>literal("shake");
        for (ClientOptions.Shake value : ClientOptions.Shake.values()) {
            shake.then(LiteralArgumentBuilder.<CommandSourceStack>literal(value.name().toLowerCase(java.util.Locale.ROOT))
                    .executes(context -> {
                        ClientOptions.SHAKE.set(value);
                        ClientOptions.SPEC.save();
                        if (value == ClientOptions.Shake.OFF) PULSES.clear();
                        message(Component.m_237110_("combatfx.shake", (int) (shakeScale() * 100)));
                        return 1;
                    }));
        }
        root.then(shake);
        root.then(LiteralArgumentBuilder.<CommandSourceStack>literal("mute").executes(ctx -> mute(true)));
        root.then(LiteralArgumentBuilder.<CommandSourceStack>literal("unmute").executes(ctx -> mute(false)));
        event.getDispatcher().register(root);
    }

    private static int mute(boolean value) {
        ClientOptions.PROMPTS.set(!value);
        ClientOptions.SPEC.save();
        if (value) {
            notice = null;
            scalingNotice = null;
            PULSES.removeIf(p -> p.motion() != HEART);
        }
        message(Component.m_237115_(value ? "combatfx.muted" : "combatfx.unmuted"));
        return 1;
    }

    private static void message(Component message) {
        var player = Minecraft.m_91087_().f_91074_;
        if (player != null) player.m_213846_(message);
    }
}
