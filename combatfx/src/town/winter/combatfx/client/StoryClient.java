package town.winter.combatfx.client;

import java.util.ArrayDeque;
import java.util.HashMap;
import java.util.Map;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvent;
import town.winter.combatfx.CombatFx;
import town.winter.combatfx.CueNetwork;
import town.winter.combatfx.StoryNetwork;

final class StoryClient {
    private static final int FADE_IN = 350, HOLD = 2600, FADE_OUT = 550;
    private static final long EXPIRE = 10_000;
    private record Pending(StoryNetwork.Line line, long queued) {}
    private static final ArrayDeque<Pending> QUEUE = new ArrayDeque<>();
    private static final Map<String, Long> RECENT = new HashMap<>();
    private static Object world;
    private static long elapsed, previous, start = -1, fadeAt = -1, defaultSince = -1;
    private static Pending active;
    private static boolean hadAlternate;
    private static int width, height;

    private StoryClient() {}

    static void initialize() { StoryNetwork.onClient(StoryClient::receive); }

    private static void time() {
        Minecraft game = Minecraft.m_91087_();
        long now = System.nanoTime() / 1_000_000;
        if (game.f_91073_ != world) {
            world = game.f_91073_;
            QUEUE.clear();
            RECENT.clear();
            active = null;
            elapsed = 0;
            previous = now;
            resetPosition();
        }
        if (!game.m_91104_() && previous != 0) elapsed += Math.max(0, now - previous);
        previous = now;
    }

    private static void resetPosition() {
        hadAlternate = false;
        defaultSince = -1;
    }

    private static void receive(StoryNetwork.Notice notice) {
        time();
        var game = Minecraft.m_91087_();
        if (world == null || notice.dimension() != CueNetwork.dimension(game.f_91073_.m_46472_().m_135782_()))
            return;
        var line = StoryNetwork.line(notice.id());
        if (line == null || RECENT.getOrDefault(line.id(), -EXPIRE) + EXPIRE > elapsed) return;
        RECENT.put(line.id(), elapsed);
        if (line.important()) CombatFx.LOG.info("剧情 · {} · {}", line.title(), line.subtitle());
        if (!ClientOptions.STORY.get() || !ClientOptions.PROMPTS.get()) return;
        var pending = new Pending(line, elapsed);
        while (QUEUE.size() >= 3) {
            var replace = QUEUE.stream().filter(entry -> !entry.line().important()).reduce((first, last) -> last);
            if (!line.important() || replace.isEmpty()) return;
            QUEUE.remove(replace.get());
        }
        if (line.important()) {
            var ordered = new ArrayDeque<Pending>();
            while (!QUEUE.isEmpty() && QUEUE.peekFirst().line().important()) ordered.addLast(QUEUE.removeFirst());
            ordered.addLast(pending);
            ordered.addAll(QUEUE);
            QUEUE.clear();
            QUEUE.addAll(ordered);
            if (active != null && !active.line().important() && fadeAt < 0) fadeAt = elapsed;
        } else QUEUE.addLast(pending);
    }

    static void tick() {
        time();
        if (!ClientOptions.STORY.get() || !ClientOptions.PROMPTS.get()) {
            active = null;
            QUEUE.clear();
            return;
        }
        QUEUE.removeIf(entry -> elapsed - entry.queued() >= EXPIRE);
        boolean reduced = ClientEffects.motionReduced();
        if (active != null && (elapsed - start >= (reduced ? HOLD : FADE_IN+HOLD+FADE_OUT)
                || fadeAt >= 0 && elapsed - fadeAt >= (reduced ? 0 : FADE_OUT))) active = null;
        var game = Minecraft.m_91087_();
        if (active != null || game.m_91104_() || game.f_91080_ != null || game.f_91066_.f_92062_) return;
        active = QUEUE.pollFirst();
        if (active == null) return;
        start = elapsed;
        fadeAt = -1;
        resetPosition();
        if (ClientOptions.SOUNDS.get() && ClientOptions.GAIN.get() > 0) {
            var id = new ResourceLocation("wintertown", active.line().dimension()
                    ? "fx.story_dimension" : "fx.story_moment");
            if (game.m_91106_().m_120384_(id) != null)
                game.m_91106_().m_120367_(SimpleSoundInstance.m_119755_(
                        SoundEvent.m_262824_(id), 1, (float) (ClientOptions.GAIN.get()*.28)));
        }
    }

    static void render(GuiGraphics gui, HudLayout layout) {
        if (active == null) return;
        time();
        if (active == null) return;
        double alpha = ClientEffects.motionReduced() ? 1 : smooth((elapsed-start)/350d)
                * (1-smooth((elapsed-start-FADE_IN-HOLD)/(double)FADE_OUT));
        if (fadeAt >= 0) alpha *= 1-smooth((elapsed-fadeAt)/(double)FADE_OUT);
        if (alpha < .025) return;
        if (width != layout.width || height != layout.height) {
            width = layout.width;
            height = layout.height;
            resetPosition();
        }
        var font = Minecraft.m_91087_().f_91062_;
        var line = active.line();
        int size = Math.min(192, width-16);
        if (size < 32) return;
        int y = height - 101;
        String title = page(line.title(), size-16, font);
        String sub = page(line.subtitle(), (int)((size-16)/.78), font);
        var box = layout.centered(y, size, 20);
        boolean defaultFree = layout.available(box);
        if (!defaultFree) defaultSince = -1;
        else if (defaultSince < 0) defaultSince = elapsed;
        int startY = defaultFree && hadAlternate && elapsed-defaultSince < 250 ? y-4 : y;
        var place = layout.above(startY, size, 20);
        if (place == null) {
            sub = "";
            place = layout.above(startY, Math.min(size, font.m_92895_(title)+16), 13);
        }
        if (place == null) return;
        hadAlternate = place.y() != y;
        for (int x = place.x(); x < place.right(); x++) {
            int edge = Math.min(x-place.x(), place.right()-1-x);
            gui.m_280509_(x, place.y(), x+1, place.bottom(), color(0x091927, alpha*.51*smooth(edge/32d)));
        }
        gui.m_280137_(font, title, place.center(), place.y()+(sub.isEmpty() ? (place.height()-8)/2 : 1),
                color(0xF5F9F7, alpha));
        if (!sub.isEmpty()) {
            var pose = gui.m_280168_();
            pose.m_85836_();
            pose.m_252880_(place.center(), place.y()+12, 0);
            pose.m_85841_(.78f, .78f, 1);
            gui.m_280137_(font, sub, 0, 0, color(0xDAE2DD, alpha));
            pose.m_85849_();
        }
    }

    private static String page(String text, int width, net.minecraft.client.gui.Font font) {
        if (font.m_92895_(text) <= width) return text;
        var pages = new java.util.ArrayList<String>();
        int begin = 0;
        while (begin < text.length()) {
            int end = begin + Character.charCount(text.codePointAt(begin));
            while (end < text.length()) {
                int next = end + Character.charCount(text.codePointAt(end));
                if (font.m_92895_(text.substring(begin, next)) > width) break;
                end = next;
            }
            pages.add(text.substring(begin, end));
            begin = end;
        }
        return pages.get((int) Math.min(pages.size()-1, Math.max(0,elapsed-start)*pages.size()/HOLD));
    }

    private static double smooth(double v) {
        double u = Math.max(0, Math.min(1, v));
        return u*u*(3-2*u);
    }

    private static int color(int rgb, double alpha) { return ((int)(alpha*255) << 24) | rgb; }
}
