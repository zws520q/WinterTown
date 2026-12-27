package town.winter.orders;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import java.util.function.Consumer;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.StringTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.SimpleMenuProvider;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.ChestMenu;
import net.minecraft.world.inventory.ClickType;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;

/** Vanilla chest transport, server-owned buttons. No item in this menu can be picked up. */
final class TownMenu extends ChestMenu {
    private final Map<Integer, Runnable> clicks = new HashMap<>();
    private final ServerPlayer owner;

    private TownMenu(int id, ServerPlayer player, boolean large) {
        super(large ? MenuType.f_39962_ : MenuType.f_39959_, id, player.m_150109_(),
                new SimpleContainer(large ? 54 : 27), large ? 6 : 3);
        owner = player;
    }

    private static void open(ServerPlayer p, String page, String heading, Consumer<TownMenu> paint) {
        p.m_5893_(new SimpleMenuProvider((id, inv, user) -> {
            var menu = new TownMenu(id, p, page.equals("homes"));
            paint.accept(menu);
            return menu;
        }, Component.m_264568_("wintertown_orders.desk." + page, heading)));
    }

    private void icon(int slot, Item item, String name, Runnable click, String... lore) {
        var stack = new ItemStack(item);
        stack.m_41714_(Component.m_237113_(name)
                .m_130940_(click == null ? ChatFormatting.GOLD : ChatFormatting.GREEN)
                .m_130938_(style -> style.m_131155_(false)));
        ListTag lines = new ListTag();
        for (String line : lore) {
            for (int first = 0; first < line.length(); first += 18) {
                var part = Component.m_237113_(line.substring(first, Math.min(line.length(), first + 18)))
                        .m_130940_(ChatFormatting.GRAY).m_130938_(s -> s.m_131155_(false));
                lines.add(StringTag.m_129297_(Component.Serializer.m_130703_(part)));
            }
        }
        stack.m_41698_("display").m_128365_("Lore", lines);
        var details = stack.m_41698_("WinterTown");
        details.m_128379_("Button", click != null);
        for (int i = 0; i < lore.length; i++) details.m_128359_("Line" + i, lore[i]);
        stack.m_41784_().m_128405_("HideFlags", 127);
        m_39261_().m_6836_(slot, stack);
        if (click != null) clicks.put(slot, click);
    }

    @Override public void m_150399_(int slot, int button, ClickType type, Player player) {
        if (player != owner || player.f_36096_ != this) return;
        var click = clicks.get(slot);
        if (click != null && type == ClickType.PICKUP && button == 0 && !owner.m_5833_()) {
            owner.m_6915_();
            click.run();
        } else {
            m_182423_();
        }
    }

    @Override public ItemStack m_7648_(Player player, int slot) {
        return ItemStack.f_41583_;
    }

    static void board(ServerPlayer p, BlockPos clicked) {
        var w = p.f_8924_.m_129783_();
        var town = TownData.get(w);
        TownVisits.refresh(w, town);
        TownEvents.teamLetter(p);
        if (clicked != null && town.bell == null) {
            open(p, "register", "小镇来客 · 登记接待钟", m -> {
                m.icon(11, Items.f_42540_, "接待轮换旅客", () -> TownVisits.register(p, clicked, false),
                        "开启轮换后，每班最多四人，天亮换班。", "两种方式都能单独约访。来客不会自行定居。");
                m.icon(12, Items.f_42614_, "只接待约访", () -> TownVisits.register(p, clicked, true));
                m.icon(13, Items.f_42777_, "接待钟 · " + TownSites.address(clicked), null,
                        "钟旁备好平地，来客需要两格高的空间。", "拆掉钟可以暂停接待，常住居民仍在。");
                m.icon(15, Items.f_42497_, "以后再说", () -> {}, "先不接待旅客。");
            });
            return;
        }
        var residents = town.settled(w);
        boolean atBell = clicked != null && clicked.equals(town.bell)
                && TownVisits.allowed(p, w) && TownVisits.close(p, clicked);
        long today = town.day;
        boolean lettersOnly = town.lettersOnly;
        String service = town.bell == null ? "尚未登记" : lettersOnly ? "只接待约访" : Guests.trainName(town.riders);
        open(p, "board", "来客簿 · " + service, m -> {
            m.icon(0, Items.f_42777_, "接待钟", null,
                    town.bell == null ? "建好小镇后，主手拿纸潜行右键一口钟，确认接待。"
                            : "主世界 " + TownSites.address(town.bell),
                    "拿纸潜行右键接待钟，可调整全镇的接待安排。");
            var flags = m.m_38853_(0).m_7993_().m_41698_("WinterTown");
            flags.m_128379_("Registered", town.bell != null);
            flags.m_128379_("LettersOnly", lettersOnly);
            if (atBell) {
                m.icon(18, Items.f_42777_, lettersOnly ? "恢复轮换" : "暂停轮换",
                        () -> mode(p, clicked, today, !lettersOnly), "调整全镇的普通来客。约访和已入住居民不受影响。");
            }
            int seat = 2;
            for (var id : town.riders) {
                if (town.bell == null || lettersOnly) break;
                var row = Guests.person(id);
                if (row == null || residents.contains(id)) continue;
                m.icon(seat++, row.icon(), row.name() + " · " + row.title(), null,
                        town.visitors.containsKey(id) ? "今天在钟旁等你。" : "等候下车，靠近钟并留出平地。",
                        "喜欢 " + row.favorite(), row.quote());
            }
            var pick = town.picks.get(p.m_20148_());
            m.icon(8, Items.f_42570_, pick == null ? "选择一张空床" : "我的床位 · " + TownSites.address(pick),
                    null, "主手拿纸，潜行右键空床，再用同样的方式点来客。", "当面确认后，全服共享入住结果。");
            m.m_38853_(8).m_7993_().m_41698_("WinterTown").m_128379_("Chosen", pick != null);
            m.icon(9, Items.f_42614_, "来信 · 特殊角色", null,
                    "拿纸潜行右键接待钟，再点绿色名字约访。", "一次约一人。次日可重新邀请。");
            int letter = 10;
            for (var id : Guests.BOOK.specials()) {
                var row = Guests.person(id);
                boolean local = residents.contains(id), available = town.available(id);
                boolean calling = town.appointment.equals(id);
                boolean canCall = atBell && !local && available && town.appointment.isEmpty();
                String state = local ? "已入住" : !available ? "尚未来信" : calling ? "今日到访"
                        : canCall ? "回信约访" : !town.appointment.isEmpty() ? "等候约访" : "可约访";
                String tip = local ? (Vivian.ID.equals(id) ? "右键本人读信。主手拿礼物，潜行右键她。每天每人一次。"
                        : "右键本人接单。用 /wtorders 看日常和好感。") : !available ? "解锁条件 · " + row.requirement()
                        : calling ? "到接待钟旁见面，给来客留出空地。"
                        : !town.appointment.isEmpty() ? "本班已有约访。等对方入住或明早换班后再约。"
                        : atBell ? "点击约来见面，由你决定是否邀请定居。" : "在接待钟旁拿纸潜行右键钟，打开此页回信。";
                m.icon(letter++, row.icon(), row.name() + " · " + state,
                        canCall ? () -> TownVisits.call(p, clicked, id, today) : null, row.title(), tip,
                        local && Vivian.ID.equals(id) ? "喜欢 " + row.favorite() : available ? row.quote() : switch (row.gate()) {
                            case "amethyst" -> "主手拿紫水晶碎片，潜行右键已登记的接待钟。碎片会保留。";
                            case "power" -> "主手拿纸，潜行右键正在转动的机械动力设备。";
                            case "harvest" -> "在玻璃顶下收获成熟的小麦等作物。";
                            default -> "同一支队伍交齐面包、南瓜汤和铁锭。";
                        });
            }
            m.icon(17, Items.f_42517_, "常住名册 · " + residents.size() + " 人",
                    () -> residents(p, clicked), "查看已入住的居民和住处。");
            m.icon(22, Items.f_42438_, "住处与邀请", null, "空床的床头或床尾都能选。纸不会消耗。",
                    "入住前请保持房间区块已加载。", "同一张床只分给一人。");
        });
    }

    private static void mode(ServerPlayer p, BlockPos bell, long day, boolean lettersOnly) {
        open(p, "mode", "调整全镇接待", m -> {
            m.icon(13, Items.f_42777_, "接待钟 · " + TownSites.address(bell), null,
                    lettersOnly ? "普通旅客将离开，之后只接待主动约来的人。" : "普通旅客将重新来访，每天最多四人。",
                    "已有的约访和常住居民不受影响。");
            m.icon(11, Items.f_42540_, lettersOnly ? "只接待约访" : "恢复轮换",
                    () -> TownVisits.changeMode(p, bell, day, lettersOnly),
                    "更改对全镇生效。", "随时可以回到接待钟旁调整。");
            m.icon(15, Items.f_42497_, "保持原样", () -> {});
        });
    }

    private static void residents(ServerPlayer p, BlockPos clicked) {
        var w = p.f_8924_.m_129783_();
        var t = TownData.get(w);
        var settled = t.settled(w);
        open(p, "homes", "常住名册 · " + settled.size() + " 人", m -> {
            int next = 0;
            for (var entry : Guests.BOOK.cast().entrySet()) {
                var id = entry.getKey();
                if (!settled.contains(id)) continue;
                var row = entry.getValue();
                var bed = t.homes.get(id);
                m.icon(next++, row.icon(), row.name() + " · " + row.title(), null,
                        bed == null ? "原住处 · " + row.place() : "床位 · " + TownSites.address(bed),
                        "喜欢 " + row.favorite(), row.settled());
            }
            m.icon(49, Items.f_42517_, "返回来客簿",
                    () -> board(p, TownVisits.close(p, clicked) && clicked.equals(t.bell) ? clicked : null));
        });
    }

    static void face(ServerPlayer p, UUID guest) {
        var t = TownData.get(p.f_8924_.m_129783_());
        String id = t.visitorId(guest);
        if (id == null || !TownVisits.present(p, t, id, guest)) {
            TownVisits.say(p, "这位来客已准备离开，请查看今天的来客簿。");
            return;
        }
        var bed = t.picks.get(p.m_20148_());
        if (bed == null) {
            TownVisits.say(p, "请先拿纸潜行右键一张空床，在床边留出落脚的位置。");
            return;
        }
        var person = Guests.person(id);
        open(p, "invite", "邀请定居 · " + person.name(), m -> {
            m.icon(11, Items.f_42540_, "确认定居 · " + person.name(),
                    () -> TownVisits.confirm(p, id, guest, bed), "住处 " + TownSites.address(bed),
                    "所有人共享结果。入住后不随早班车离开。");
            m.icon(13, person.icon(), person.title() + " · " + person.name(), null,
                    person.quote(), "喜欢 " + person.favorite());
            m.icon(15, Items.f_42497_, "再考虑一下", () -> {}, "先不占用这张床。");
        });
    }
}
