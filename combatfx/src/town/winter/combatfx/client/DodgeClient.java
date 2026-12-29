package town.winter.combatfx.client;

import com.mojang.blaze3d.platform.InputConstants;
import net.combatroll.client.Keybindings;
import net.combatroll.client.RollEffect;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.InputEvent;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import town.winter.combatfx.CombatFx;
import town.winter.combatfx.dodge.DodgeNetwork;
import town.winter.combatfx.dodge.DodgeState;

@Mod.EventBusSubscriber(modid = CombatFx.ID, value = Dist.CLIENT)
public final class DodgeClient {
    private static final int PRESS = 1;
    private static int tick;
    private static int sequence;
    private static int predictedSequence;
    private static int predictedAt;
    private static boolean predictedAction;
    private record Attack(net.minecraft.world.entity.Entity target, int slot,
                          net.minecraft.world.item.ItemStack item, int expires) {}
    private static Attack attack;
    private static int pressed = Integer.MIN_VALUE / 2;
    private static int receivedAt;
    private static int age;
    private static int fullSince = Integer.MIN_VALUE / 2;
    private static int showSince;
    private static boolean wasFull = true;
    private static DodgeNetwork.View view;
    private static Component label = Component.m_237115_("hud.wintertown.dodge");
    private static Object level;

    private DodgeClient() {}

    static void initialize() { DodgeNetwork.onClient(DodgeClient::receive); }
    public static boolean active() {
        var game = Minecraft.m_91087_();
        return view != null && game.f_91073_ == level && game.f_91074_ != null;
    }

    public static boolean acting() {
        return active() && (predictedSequence != 0 && predictedAction && tick - predictedAt < DodgeState.ACTION
                || age < view.action());
    }

    private static boolean takingInput() {
        var game = Minecraft.m_91087_();
        return active() && game.f_91080_ == null && game.m_91396_() && !game.m_91104_();
    }

    @SubscribeEvent
    public static void key(InputEvent.Key event) {
        if (event.getAction() != PRESS || !takingInput()) return;
        var input = InputConstants.m_84827_(event.getKey(), event.getScanCode());
        if (Minecraft.m_91087_().f_91066_.f_92096_.isActiveAndMatches(input)) captureAttack();
        var binding = Keybindings.roll;
        if (binding != null && binding.isActiveAndMatches(input)) pressed = tick;
    }

    @SubscribeEvent
    public static void mouse(InputEvent.MouseButton.Pre event) {
        if (event.getAction() != PRESS || !takingInput()) return;
        var input = InputConstants.Type.MOUSE.m_84895_(event.getButton());
        if (Minecraft.m_91087_().f_91066_.f_92096_.isActiveAndMatches(input) && captureAttack())
            event.setCanceled(true);
        var binding = Keybindings.roll;
        if (binding != null && binding.isActiveAndMatches(input)) pressed = tick;
    }

    private static boolean captureAttack() {
        if (!acting()) return false;
        int remaining = Math.max(0, view.action()-age);
        if (predictedSequence != 0 && predictedAction)
            remaining = Math.max(remaining,DodgeState.ACTION-(tick-predictedAt));
        if (remaining > DodgeState.FOLLOW_UP || attack != null) return true;
        var game = Minecraft.m_91087_();
        if (game.f_91077_ instanceof net.minecraft.world.phys.EntityHitResult hit) {
            var player = game.f_91074_;
            attack = new Attack(hit.m_82443_(), player.m_150109_().f_35977_,
                    player.m_21205_().m_41777_(), tick+DodgeState.FOLLOW_UP+1);
        }
        return true;
    }

    private static void flushAttack(Minecraft game) {
        if (attack == null) return;
        var player = game.f_91074_;
        if (!takingInput() || tick > attack.expires() || player.m_150109_().f_35977_ != attack.slot()
                || !net.minecraft.world.item.ItemStack.m_41728_(attack.item(),player.m_21205_())) {
            attack = null;
            return;
        }
        while (game.f_91066_.f_92096_.m_90859_()) { /* Consume the buffered press. */ }
        if (acting()) return;
        var target = attack.target();
        attack = null;
        if (target.m_6084_() && target.m_9236_() == player.m_9236_() && game.f_91072_ != null
                && game.f_91077_ instanceof net.minecraft.world.phys.EntityHitResult hit
                && hit.m_82443_() == target) {
            game.f_91072_.m_105223_(player,target);
            player.m_6674_(net.minecraft.world.InteractionHand.MAIN_HAND);
        }
    }

    private static void visual(Player player, short x, short z) {
        RollEffect.playVisuals(new RollEffect.Visuals("combatroll:roll", RollEffect.Particles.PUFF), player,
                new Vec3(x/32767.0, 0, z/32767.0));
    }

    private static void reset(Object currentLevel) {
        view = null;
        attack = null;
        level = currentLevel;
        sequence = 0;
        predictedSequence = 0;
        pressed = Integer.MIN_VALUE / 2;
        wasFull = true;
    }

    private static void receive(DodgeNetwork.View incoming) {
        var game = Minecraft.m_91087_();
        if (game.f_91074_ == null || game.f_91073_ == null) return;
        if (level != game.f_91073_) reset(game.f_91073_);
        if (incoming.kind() == DodgeNetwork.REMOTE) {
            if (game.f_91073_.m_6815_(incoming.entity()) instanceof Player remote && remote != game.f_91074_)
                visual(remote, incoming.x(), incoming.z());
            return;
        }
        if (incoming.entity() != game.f_91074_.m_19879_()) return;
        if (incoming.kind() == DodgeNetwork.DISABLED) {
            reset(level);
            return;
        }
        if (view != null && incoming.session() != view.session()) {
            if (incoming.session() < view.session()) return;
            reset(level);
        }
        if (view != null && incoming.tick() < view.tick()) return;
        if (incoming.kind() == DodgeNetwork.ACCEPTED || incoming.kind() == DodgeNetwork.REJECTED) {
            if (incoming.sequence() == predictedSequence) {
                int transit = tick - predictedAt;
                age = Math.max(0, transit / 2);
                predictedSequence = 0;
                if (!predictedAction && incoming.kind() == DodgeNetwork.ACCEPTED)
                    visual(game.f_91074_, incoming.x(), incoming.z());
            } else if (incoming.kind() == DodgeNetwork.ACCEPTED) {
                visual(game.f_91074_, incoming.x(), incoming.z());
            }
        } else {
            age = 0;
        }
        view = incoming;
        receivedAt = tick - age;
    }

    @SubscribeEvent
    public static void tick(TickEvent.ClientTickEvent event) {
        if (event.phase != TickEvent.Phase.START) return;
        ++tick;
        var game = Minecraft.m_91087_();
        if (level != game.f_91073_) reset(game.f_91073_);
        if (!active()) return;
        age = tick - receivedAt;
        flushAttack(game);
        if (predictedSequence != 0 && tick - predictedAt > 30) predictedSequence = 0;
        var binding = Keybindings.roll;
        if (binding != null) while (binding.m_90859_()) { /* Raw press edges are handled above. */ }
        if (!takingInput() || DodgeState.inputExpired(pressed, tick)) {
            pressed = Integer.MIN_VALUE / 2;
            return;
        }
        if (predictedSequence != 0 || age < view.cooldown() || displayedCharges() <= 0) return;
        var player = game.f_91074_;
        double playerYaw = Math.toRadians(player.m_146908_());
        double strafe = player.f_108618_.f_108566_;
        double forward = player.f_108618_.f_108567_;
        if (strafe == 0 && forward == 0) forward = 1;
        var direction = new Vec3(strafe*Math.cos(playerYaw) - forward*Math.sin(playerYaw), 0,
                forward*Math.cos(playerYaw) + strafe*Math.sin(playerYaw)).m_82541_();
        short x = (short) Math.round(direction.f_82479_ * 32767);
        short z = (short) Math.round(direction.f_82481_ * 32767);
        int budget = DodgeState.BUFFER - (tick - pressed);
        pressed = Integer.MIN_VALUE / 2;
        DodgeNetwork.request(new DodgeNetwork.Input(view.session(), ++sequence, x, z, budget));
        predictedAction = player.m_20096_() && !player.m_6117_();
        if (predictedAction) visual(player, x, z);
        predictedSequence = sequence;
        predictedAt = tick;
    }

    private static int displayedCharges() {
        return view.charges() + (age >= view.action() + view.recharge() - view.progress()
                && view.charges() < view.limit() ? 1 : 0);
    }

    static void render(GuiGraphics gui, HudLayout layout, float partialTick, boolean reduced) {
        if (!takingInput() || view.limit() == 0) return;
        var game = Minecraft.m_91087_();
        int available = displayedCharges();
        boolean full = available >= view.limit() && predictedSequence == 0;
        if (full && !wasFull) fullSince = tick;
        if (!full && wasFull) showSince = tick;
        wasFull = full;
        double opacity = full ? 1 - smooth((tick + partialTick - fullSince - 12)/8)
                : smooth((tick + partialTick - showSince)/2.4);
        if (reduced) opacity = full ? 0 : 1;
        int c = layout.center;
        int w = Math.min(116, layout.width - c - 104);
        if (w < 56 || layout.height < 240) return;
        int baseY = layout.height - 78;
        HudLayout.Box box = null;
        for (var candidate : new HudLayout.Box[] {new HudLayout.Box(c+96,baseY,w,22),
                new HudLayout.Box(c-96-w,baseY,w,22), new HudLayout.Box(c+96,baseY-26,w,22)}) {
            box = layout.claim(candidate,4);
            if (box != null) break;
        }
        if (opacity <= 0 || box == null) return;
        int x = box.x(), y = box.y();
        int color = available == 0 ? 0xFFDB93 : 0xA9F6DA;
        gui.m_280509_(x, y, x + w, y + 22, alpha(0x10253B, opacity * .35));
        gui.m_280509_(x, y + 21, x + w, y + 22, alpha(0x94BBCB, opacity * .55));
        if (w >= 78) gui.m_280430_(game.f_91062_, label, x+5, y+3, alpha(color, opacity));
        String count = available + "/" + view.limit();
        gui.m_280056_(game.f_91062_, count, x+w-5-game.f_91062_.m_92895_(count), y+3,
                alpha(color, opacity), false);
        double fill = Math.min(1, (view.progress() + Math.max(0, age - view.action() + partialTick))
                / view.recharge());
        if (available > view.charges()) fill = 0;
        for (int i = 0; i < view.limit(); ++i) {
            int left = x+5 + i*(w-10)/view.limit();
            int right = x+5 + (i+1)*(w-10)/view.limit() - 2;
            gui.m_280509_(left, y+13, right, y+18, alpha(0x345067, opacity));
            double level = i < available ? 1 : i == available ? fill : 0;
            double strength = i == available - 1 && predictedSequence != 0 ? .35 : .82;
            if (level > 0) gui.m_280509_(left, y+13, left+(int)Math.round((right-left)*level), y+18,
                    alpha(color, opacity * strength));
        }
    }

    private static int alpha(int color, double opacity) {
        return ((int) Math.round(255 * opacity) << 24) | color;
    }

    private static double smooth(double value) {
        double t = Math.max(0, Math.min(1, value));
        return t*t*(3-2*t);
    }
}
