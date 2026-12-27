package town.winter.orders;

import com.creeperyang.contactquests.utils.ContactMailNbt;
import com.flechazo.contact.common.item.ParcelItem;
import com.flechazo.contact.common.screenhandler.PostboxScreenHandler;
import com.flechazo.contact.network.ActionMessage;
import com.withouthonor.npcs.common.reputation.FactionRegistry;
import com.withouthonor.npcs.common.storage.PlayerStateManager;
import java.util.LinkedHashMap;
import java.util.Map;
import net.minecraft.commands.Commands;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.event.RegisterCommandsEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import town.winter.orders.OrderBook.Daily;
import town.winter.orders.OrderBook.Good;

/** The overworld clock determines today's offers, even when the sender is in another dimension.
 * WH holds one progress variable per player and resident. No team resets or tick work. */
@Mod.EventBusSubscriber(modid = "wintertown_orders")
public final class DailyOrders {
    private DailyOrders() {}

    private record Offer(long day, Good good, int delivered) {
        boolean full() { return delivered == good.count(); }

        String summary() {
            return good.name() + " " + delivered + "/" + good.count() + " " + good.unit();
        }
    }

    private static boolean met(ServerPlayer player, Daily daily) {
        // Blueprint founders predate the guestbook. Later visitors must actually move in.
        if (!Guests.person(daily.role()).founder()
                && !TownData.get(player.f_8924_.m_129783_()).homes.containsKey(daily.role())) return false;
        return PlayerStateManager.get(player.f_8924_).hasFlag(player.m_20148_(), "wt_met_" + daily.role());
    }

    private static String key(Daily daily) {
        return "wt_daily_" + daily.role();
    }

    private static Offer today(ServerPlayer player, Daily daily) {
        var level = player.f_8924_.m_129783_();
        var id = player.m_20148_();
        long day = DailyRoll.day(level.m_46468_());
        int index = DailyRoll.index(level.m_7328_(), id, daily.role(), day, daily.goods().size());
        var good = daily.goods().get(index);
        String saved = PlayerStateManager.get(player.f_8924_).getVar(id, key(daily));
        return new Offer(day, good, DailyRoll.progress(saved, day, good.id(), good.count()));
    }

    public static String page(ServerPlayer player, String token) {
        for (var daily : OrderBook.DAILY) {
            if (!daily.page().equals(token)) continue;
            var offer = today(player, daily);
            String header = "今日个人委托 · " + offer.summary();
            String instructions = offer.full() ? daily.thanks()
                    : offer.good().line() + "\n请用邮筒寄给「" + daily.address() + "」。每收一份，好感+1。";
            return header + "\n" + instructions + "\n天亮换新，睡过夜也算。用 /wtorders 查进度和好感。";
        }
        return null;
    }

    @SubscribeEvent
    public static void commands(RegisterCommandsEvent event) {
        event.getDispatcher().register(Commands.m_82127_("wtorders").executes(ctx -> {
            var player = ctx.getSource().m_81375_();
            var level = player.f_8924_.m_129783_();
            var settled = TownData.get(level).settled(level);
            var state = PlayerStateManager.get(player.f_8924_);
            message(player, "daily.header");
            for (var daily : OrderBook.DAILY) {
                boolean known = met(player, daily);
                if (!known && !settled.contains(daily.role())) {
                    message(player, "daily.away", daily.resident());
                    continue;
                }
                var offer = today(player, daily);
                String status = !known ? "visit" : offer.full() ? "done" : "open";
                int score = state.getReputation(player.m_20148_(), daily.faction());
                var faction = FactionRegistry.get().byId(daily.faction());
                String tier = faction == null ? "" : faction.tierFor(score).name();
                // A teammate can have earned affinity by mail before meeting the resident.
                message(player, "daily." + status, daily.address(), offer.summary(), score, tier);
            }
            if (settled.contains(Vivian.ID)) TownVisits.say(player, Vivian.progress(player));
            return 1;
        }));
    }

    public static Map<String, Integer> targets(ServerPlayer player, Map<String, Integer> original) {
        // Never add private addresses to a shared/cached CQ result.
        Map<String, Integer> result = new LinkedHashMap<>(original);
        for (var daily : OrderBook.DAILY) {
            if (met(player, daily) && !today(player, daily).full()) result.put(daily.address(), 0);
        }
        return result;
    }

    public static boolean receive(ServerPlayer player, String name) {
        if (!(player.f_36096_ instanceof PostboxScreenHandler box)) return false;
        for (var daily : OrderBook.DAILY) {
            if (!daily.address().equals(name)) continue;
            if (!met(player, daily)) {
                message(player, "daily.locked", daily.resident());
            } else {
                accept(player, box, daily, today(player, daily));
            }
            return true;
        }
        return false;
    }

    private static void accept(ServerPlayer player, PostboxScreenHandler box, Daily daily, Offer offer) {
        ItemStack parcel = box.parcel.m_8020_(0);
        if (offer.full()) {
            message(player, "daily.closed", daily.resident());
            return;
        }
        if (!(parcel.m_41720_() instanceof ParcelItem) || parcel.m_41613_() != 1) {
            message(player, "daily.parcel", daily.address(), offer.summary());
            return;
        }

        // CQ decodes fresh stacks. Only commit the modified parcel after WH accepts its new value.
        var contents = ContactMailNbt.INSTANCE.readContents(parcel);
        var rest = new SimpleContainer(contents.size());
        int progress = offer.delivered();
        int slots = 0;
        for (var stack : contents) {
            String id = BuiltInRegistries.f_257033_.m_7981_(stack.m_41720_()).toString();
            if (id.equals(offer.good().id())) {
                int taken = DailyRoll.accepted(offer.good().count(), progress, stack.m_41613_());
                progress += taken;
                stack.m_41774_(taken);
            }
            if (!stack.m_41619_()) rest.m_6836_(slots++, stack);
        }
        int accepted = progress - offer.delivered();
        if (accepted == 0) {
            message(player, "daily.parcel", daily.address(), offer.summary());
            return;
        }

        var remainder = ItemStack.f_41583_;
        if (slots > 0) {
            remainder = parcel.m_41777_();
            ContactMailNbt.INSTANCE.writeContents(remainder, rest);
        }
        var state = PlayerStateManager.get(player.f_8924_);
        String value = DailyRoll.save(offer.day(), offer.good().id(), progress);
        if (!state.setVar(player.m_20148_(), key(daily), value)) {
            message(player, "daily.busy");
            return;
        }
        box.parcel.m_6836_(0, remainder);
        TownOrders.credit(player, daily.resident(), daily.faction(), accepted);
        new ActionMessage(1, "").sendTo(player);
        String status = progress == offer.good().count() ? "daily.complete" : "daily.partial";
        message(player, status, daily.resident(), offer.good().name(), progress, offer.good().count(), accepted);
        if (slots > 0) message(player, "daily.remainder");
    }

    private static void message(ServerPlayer player, String key, Object... args) {
        player.m_213846_(Component.m_237110_("wintertown_orders." + key, args));
    }
}
