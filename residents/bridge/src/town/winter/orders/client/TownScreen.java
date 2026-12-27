package town.winter.orders.client;

import it.unimi.dsi.fastutil.ints.Int2ObjectMaps;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.inventory.ContainerScreen;
import net.minecraft.ChatFormatting;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.contents.TranslatableContents;
import net.minecraft.network.protocol.game.ServerboundContainerClickPacket;
import net.minecraft.world.inventory.ChestMenu;
import net.minecraft.world.inventory.ClickType;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.ScreenEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/** Present WinterTown's server-owned menus as a station register. The server alone owns
 * choices, advancement checks, distances and arrival times. No client-side inventory moves. */
@Mod.EventBusSubscriber(modid = "wintertown_orders", value = Dist.CLIENT)
public final class TownScreen extends Screen {
    private static final String PREFIX = "wintertown_orders.desk.";
    private static final int WIDTH = 392, HEIGHT = 232, PER_PAGE = 8;
    private static final int INK = 0xff233c3d, MUTED = 0xff546662, FOREST = 0xff1d4b47;
    private static final int PAPER = 0xfff2e7cb, WHITE = 0xfffff6df, BRASS = 0xffebbc69;
    private static final int LINE = 0xffc8b998, RED = 0xff8c4333, TEAL = 0xff286353;
    private static final int CLOSE = -1, BACK = -2, NEXT = -3;
    private record Region(int x, int y, int width, int height, int slot) {
        boolean contains(int mx, int my) {
            return mx >= x && mx < x + width && my >= y && my < y + height;
        }
    }

    private final ChestMenu menu;
    private final String page;
    private final List<Region> areas = new ArrayList<>();
    private int pageIndex, hover, mouseX, mouseY, left, top;
    private float scale;

    @SubscribeEvent
    public static void onOpen(ScreenEvent.Opening event) {
        if (!(event.getNewScreen() instanceof ContainerScreen original)) return;
        var title = original.m_96636_();
        if (!(title.m_214077_() instanceof TranslatableContents key)
                || !key.m_237508_().startsWith(PREFIX)) return;
        var page = key.m_237508_().substring(PREFIX.length());
        if (!List.of("register", "mode", "invite", "board", "homes").contains(page)) return;
        event.setNewScreen(new TownScreen(title, original.m_6262_(), page));
    }

    private TownScreen(Component title, ChestMenu menu, String page) {
        super(title);
        this.menu = menu;
        this.page = page;
    }

    @Override protected void m_7856_() {
        scale = Math.min(1f, Math.min((f_96543_ - 8f) / WIDTH, (f_96544_ - 8f) / HEIGHT));
        left = (int) ((f_96543_ - WIDTH * scale) / 2);
        top = (int) ((f_96544_ - HEIGHT * scale) / 2);
    }

    @Override public boolean m_7043_() { return false; }

    @Override public void m_7379_() {
        var p = f_96541_.f_91074_;
        if (p != null && p.f_36096_ == menu) p.m_6915_();
        else super.m_7379_();
    }

    @Override public boolean m_7933_(int key, int scan, int modifiers) {
        if (f_96541_.f_91066_.f_92092_.m_90832_(key, scan)) {
            m_7379_();
            return true;
        }
        return super.m_7933_(key, scan, modifiers);
    }

    private int local(double value, int origin) { return (int) Math.floor((value - origin) / scale); }
    private ItemStack stack(int slot) { return menu.m_38853_(slot).m_7993_(); }
    private String name(int slot) {
        return stack(slot).m_41619_() ? "" : stack(slot).m_41786_().getString();
    }
    private String detail(int slot, int line) {
        var data = stack(slot).m_41737_("WinterTown");
        return data == null ? "" : data.m_128461_("Line" + line);
    }
    private boolean flag(int slot, String key) {
        var data = stack(slot).m_41737_("WinterTown");
        return data != null && data.m_128471_(key);
    }
    private boolean active(int slot) { return flag(slot, "Button"); }

    @Override public boolean m_6375_(double x, double y, int button) {
        if (button != 0) return false;
        for (Region r : areas) {
            if (!r.contains(local(x, left), local(y, top))) continue;
            var p = f_96541_.f_91074_;
            if (p == null || p.f_36096_ != menu) return false;
            switch (r.slot) {
                case CLOSE -> m_7379_();
                case BACK -> pageIndex = Math.max(0, pageIndex - 1);
                case NEXT -> pageIndex++;
                default -> {
                    if (!active(r.slot)) return false;
                    p.f_108617_.m_104955_(new ServerboundContainerClickPacket(menu.f_38840_, menu.m_182424_(),
                            r.slot, 0, ClickType.PICKUP, menu.m_142621_(), Int2ObjectMaps.emptyMap()));
                }
            }
            return true;
        }
        return false;
    }

    private boolean area(int slot, int x, int y, int w, int h) {
        var r = new Region(x, y, w, h, slot);
        areas.add(r);
        if (!r.contains(mouseX, mouseY)) return false;
        if (slot >= 0) hover = slot;
        return true;
    }

    private void text(GuiGraphics g, String s, int x, int y, int color) {
        g.m_280056_(f_96547_, s, x, y, color, false);
    }
    private void center(GuiGraphics g, String s, int x, int y, int color) {
        text(g, s, x - f_96547_.m_92895_(s) / 2, y, color);
    }
    private void box(GuiGraphics g, int x, int y, int w, int h, int border, int fill) {
        g.m_280509_(x, y, x + w, y + h, border);
        g.m_280509_(x + 1, y + 1, x + w - 1, y + h - 1, fill);
    }
    private void action(GuiGraphics g, int slot, String s, int x, int y, int w, boolean primary) {
        boolean over = area(slot, x, y, w, 21);
        box(g, x, y, w, 21, primary ? INK : LINE,
                primary ? (over ? 0xff377865 : FOREST) : (over ? 0xffffecc3 : WHITE));
        center(g, s, x + w / 2, y + 7, primary ? WHITE : INK);
    }
    private void section(GuiGraphics g, String label, String hint, int y) {
        text(g, label, 15, y, FOREST);
        int end = WIDTH - 15 - f_96547_.m_92895_(hint);
        g.m_280509_(22 + f_96547_.m_92895_(label), y + 4, end - 6, y + 5, LINE);
        text(g, hint, end, y, MUTED);
    }
    private void passenger(GuiGraphics g, int slot, int x, int y, int width, boolean special) {
        if (stack(slot).m_41619_()) {
            box(g, x, y, width, 30, LINE, 0xffebe0c6);
            center(g, "空席", x + width / 2, y + 11, MUTED);
            return;
        }
        var parts = name(slot).split(" · ", 2);
        boolean over = area(slot, x, y, width, 30);
        boolean allowed = active(slot);
        box(g, x, y, width, 30, over ? FOREST : allowed ? TEAL : LINE, over ? 0xffffedbe : WHITE);
        g.m_280480_(stack(slot), x + 6, y + 7);
        text(g, parts[0], x + 26, y + 5, INK);
        if (parts.length > 1) text(g, parts[1], x + 26, y + 17, allowed ? TEAL : MUTED);
        if (special) {
            String job = detail(slot, 0);
            int jobX = x + width - f_96547_.m_92895_(job) - 5;
            if (jobX >= x + 28 + f_96547_.m_92895_(parts[0])) text(g, job, jobX, y + 5, RED);
            if (allowed) text(g, ">", x + width - 12, y + 17, TEAL);
        }
    }

    private void board(GuiGraphics g) {
        boolean started = flag(0, "Registered");
        boolean lettersOnly = flag(0, "LettersOnly");
        boolean available = false;
        for (int i = 10; i <= 16; i++) available |= active(i);
        section(g, "今日旅客", started && lettersOnly ? "普通车次暂停" : "天亮换班  /  当面邀请才能定居", 40);
        if (started && !lettersOnly) {
            for (int i = 0; i < 4; i++) passenger(g, 2 + i, 15 + i * 92, 54, 86, false);
        } else {
            box(g, 15, 54, WIDTH - 30, 30, LINE, WHITE);
            center(g, started ? "现在只接待约访。可在接待钟旁恢复普通车次。" : detail(0, 0), WIDTH / 2, 65, INK);
        }
        section(g, "小镇来信", available ? "点击绿色的回信选项，约一人到钟旁见面" : "拿纸潜行右键接待钟可约访", 93);
        for (int i = 0; i < 3; i++) passenger(g, 10 + i, 15 + i * 123, 107, 116, true);
        for (int i = 0; i < 3; i++) passenger(g, 13 + i, 15 + i * 89, 141, 83, true);
        passenger(g, 16, 282, 141, 95, true);

        g.m_280509_(5, 180, WIDTH - 5, HEIGHT - 5, 0xffe4d7b9);
        area(0, 14, 184, 175, 17);
        g.m_280480_(stack(0), 15, 184);
        String bell = started ? "接待钟   " + detail(0, 0) : "接待钟尚未登记";
        text(g, f_96547_.m_92834_(bell, 150), 37, 189, INK);
        area(8, 14, 202, 175, 20);
        g.m_280480_(stack(8), 15, 203);
        String bed = flag(8, "Chosen") ? name(8) : "拿纸潜行右键空床，再点来客";
        text(g, f_96547_.m_92834_(bed, 150), 37, 208, INK);
        if (active(18)) action(g, 18, name(18), 193, 193, 61, false);
        action(g, 17, name(17), 260, 193, 117, true);
    }

    private void homes(GuiGraphics g) {
        int count = 0;
        while (count < 45 && !stack(count).m_41619_()) count++;
        int pages = Math.max(1, (count + PER_PAGE - 1) / PER_PAGE);
        pageIndex = Math.min(pageIndex, pages - 1);
        section(g, "已入住", "指向名字查看喜好和近况", 40);
        if (count == 0) {
            center(g, "这里还没有人落户。", WIDTH / 2, 101, FOREST);
            center(g, "先拿纸潜行右键空床，再拿纸潜行右键来客。", WIDTH / 2, 121, MUTED);
        }
        for (int i = 0; i < PER_PAGE; i++) {
            int slot = pageIndex * PER_PAGE + i;
            if (slot >= count) break;
            int x = 15 + i % 2 * 184, y = 54 + i / 2 * 34;
            boolean over = area(slot, x, y, 178, 30);
            box(g, x, y, 178, 30, over ? FOREST : LINE, over ? 0xffffedbe : WHITE);
            g.m_280480_(stack(slot), x + 6, y + 7);
            text(g, name(slot), x + 27, y + 5, INK);
            text(g, f_96547_.m_92834_(detail(slot, 0), 147), x + 27, y + 17, MUTED);
        }
        action(g, 49, "返回来客簿", 15, 196, 96, true);
        if (pageIndex > 0) action(g, BACK, "上一页", 203, 196, 54, false);
        center(g, (pageIndex + 1) + " / " + pages, 289, 203, MUTED);
        if (pageIndex + 1 < pages) action(g, NEXT, "下一页", 322, 196, 54, false);
    }

    private void confirm(GuiGraphics g) {
        g.m_280480_(stack(13), WIDTH / 2 - 8, 47);
        center(g, name(13), WIDTH / 2, 70, FOREST);
        g.m_280509_(46, 88, WIDTH - 46, 89, LINE);
        int y = 99;
        var lines = f_96547_.m_92923_(Component.m_237113_(detail(13, 0)), WIDTH - 64);
        for (var line : lines) {
            g.m_280649_(f_96547_, line, (WIDTH - f_96547_.m_92724_(line)) / 2, y, INK, false);
            y += 12;
        }
        center(g, detail(13, 1), WIDTH / 2, 127, MUTED);
        box(g, 26, 145, WIDTH - 52, 34, LINE, WHITE);
        center(g, detail(11, 0), WIDTH / 2, 152, RED);
        center(g, detail(11, 1), WIDTH / 2, 165, MUTED);
        if (page.equals("register")) {
            action(g, 11, name(11), 26, 193, 108, true);
            action(g, 12, name(12), 142, 193, 108, true);
            action(g, 15, name(15), 258, 193, 108, false);
        } else {
            action(g, 11, name(11), 60, 193, 130, true);
            action(g, 15, name(15), 202, 193, 130, false);
        }
    }

    private void tooltip(GuiGraphics g, int mx, int my) {
        var lines = new ArrayList<FormattedCharSequence>();
        int width = Math.min(216, f_96543_ / 2 - 22);
        for (int i = -1; i < 4; i++) {
            var s = i < 0 ? name(hover) : detail(hover, i);
            if (s.isBlank()) break;
            var color = i < 0 ? ChatFormatting.GOLD : ChatFormatting.WHITE;
            lines.addAll(f_96547_.m_92923_(Component.m_237113_(s).m_130940_(color), width));
        }
        g.m_280245_(f_96547_, lines, mx, my);
    }

    @Override public void m_88315_(GuiGraphics g, int mx, int my, float delta) {
        m_280273_(g);
        mouseX = local(mx, left);
        mouseY = local(my, top);
        areas.clear();
        hover = -1;
        var pose = g.m_280168_();
        pose.m_85836_();
        pose.m_85837_(left, top, 0);
        pose.m_85841_(scale, scale, 1);
        g.m_280509_(2, 3, WIDTH + 2, HEIGHT + 3, 0x88000000);
        box(g, 0, 0, WIDTH, HEIGHT, 0xff142625, FOREST);
        box(g, 4, 4, WIDTH - 8, HEIGHT - 8, BRASS, PAPER);
        g.m_280509_(5, 5, WIDTH - 5, 31, FOREST);
        text(g, "冬日小镇", 16, 14, BRASS);
        center(g, m_96636_().getString(), WIDTH / 2, 14, WHITE);
        boolean close = area(CLOSE, WIDTH - 32, 7, 23, 22);
        center(g, "×", WIDTH - 21, 14, close ? BRASS : WHITE);

        switch (page) {
            case "board" -> board(g);
            case "homes" -> homes(g);
            default -> confirm(g);
        }
        pose.m_85849_();
        if (hover >= 0 && !stack(hover).m_41619_() && (page.equals("board") || page.equals("homes"))) {
            tooltip(g, mx, my);
        }
    }
}
