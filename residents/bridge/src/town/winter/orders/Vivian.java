package town.winter.orders;

import com.withouthonor.npcs.common.storage.PlayerStateManager;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.StringTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;

/** Called only from a main-hand interaction with the actual character, on the server thread. */
final class Vivian {
    static final String ID = "vivian";
    static final String GIFT_DAY = "wt_vivian_gift_day";
    private static final String RECEIVED = "wt_vivian_keepsake";

    static String progress(ServerPlayer player) {
        var state = PlayerStateManager.get(player.f_8924_);
        var who = player.m_20148_();
        long day = DailyRoll.day(player.f_8924_.m_129783_().m_46468_());
        long last = GiftRules.lastDay(state.getVar(who, GIFT_DAY));
        String gift = GiftRules.available(last, day) ? "今日可送礼" : last == day ? "今日已送礼" : "暂不能送礼";
        int score = state.getReputation(who, "wt_vivian");
        String story = state.hasFlag(who, RECEIVED) ? "已收到回信"
                : state.hasFlag(who, "wt_vivian_read_3") ? "主手空着，潜行右键她领取回信"
                : state.hasFlag(who, "wt_vivian_read_2") ? nextScene(score, 8, "第三段")
                : state.hasFlag(who, "wt_vivian_read_1") ? nextScene(score, 3, "第二段")
                : "找她聊伞柄里的信";
        return "薇薇安 · " + gift + " · " + story;
    }

    private static String nextScene(int score, int threshold, String scene) {
        return score >= threshold ? "可以读" + scene + "了" : "再加 " + (threshold - score) + " 点好感可读" + scene;
    }

    static void visit(ServerPlayer player) {
        var state = PlayerStateManager.get(player.f_8924_);
        var who = player.m_20148_();
        var stack = player.m_21205_();
        if (stack.m_41619_()) {
            if (state.hasFlag(who, "wt_vivian_read_3")) keepsake(player, state);
            else TownVisits.say(player, progress(player) + "。");
            return;
        }
        String item = BuiltInRegistries.f_257033_.m_7981_(stack.m_41720_()).toString();
        int points = GiftRules.pointsFor(item);
        if (points == 0) {
            TownVisits.say(player, "薇薇安轻轻摇了摇头。她喜欢紫水晶碎片、丁香和曲奇。物品已保留。");
            return;
        }
        long day = DailyRoll.day(player.f_8924_.m_129783_().m_46468_());
        long last = GiftRules.lastDay(state.getVar(who, GIFT_DAY));
        if (!GiftRules.available(last, day)) {
            TownVisits.say(player, last == day ? "薇薇安今天已经收过您的礼物了。等明早再来吧。"
                    : "送礼日期还没到，物品已保留。");
            return;
        }
        if (!state.setVar(who, GIFT_DAY, Long.toString(day))) {
            TownVisits.say(player, "暂时无法记下赠礼。物品已保留，请稍后再来。");
            return;
        }
        stack.m_41774_(1);
        TownOrders.credit(player, Guests.person(ID).name(), "wt_vivian", points);
        String reply = switch (item) {
            case GiftRules.AMETHYST_SHARD -> "叮……和我头一回听见镇上的钟时一样。我想把它挂在伞柄上。";
            case GiftRules.LILAC -> "您怎么知道我在等这一枝？请稍等，我找一页没有预言的纸，把它夹好。";
            default -> "我本来想留到下午茶的。嗯……您能当作没听见刚才那声咔嚓吗？";
        };
        TownVisits.say(player, "薇薇安  §d好感 +" + points + "§r\n" + reply);
    }

    private static void keepsake(ServerPlayer player, PlayerStateManager state) {
        var who = player.m_20148_();
        if (state.hasFlag(who, RECEIVED)) {
            TownVisits.say(player, "那封回信已经亲手交给您了。想再听结局，随时来和我聊聊吧。");
            return;
        }
        var person = Guests.person(ID);
        var book = new ItemStack(Items.f_42615_);
        var tag = book.m_41784_();
        tag.m_128359_("title", person.story());
        tag.m_128359_("author", person.name());
        var pages = new ListTag();
        for (int i = 0; i < person.pages().size(); i++) {
            boolean first = state.hasFlag(who, "wt_vivian_first_" + (i + 1));
            String page = person.pages().get(i).get(first ? 0 : 1);
            if (i == 0) page = "致 " + player.m_7755_().getString() + "\n\n" + page;
            pages.add(StringTag.m_129297_(Component.Serializer.m_130703_(Component.m_237113_(page))));
        }
        tag.m_128365_("pages", pages);
        player.m_21008_(InteractionHand.MAIN_HAND, book);
        state.setFlag(who, RECEIVED, true);
        TownVisits.say(player, "收到了薇薇安的亲笔回信《" + person.story() + "》。对着空处右键翻阅。");
    }

    private Vivian() {}
}
