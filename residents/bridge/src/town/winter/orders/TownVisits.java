package town.winter.orders;

import com.mojang.logging.LogUtils;
import com.withouthonor.npcs.common.entity.CompanionEntity;
import com.withouthonor.npcs.common.storage.CompanionIndex;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.item.Items;
import org.slf4j.Logger;

/** All decisions are rechecked on the server at the time of the click. */
final class TownVisits {
    private static final Logger LOG = LogUtils.getLogger();

    static void say(ServerPlayer player, String message) {
        player.m_213846_(Component.m_237113_("§6[冬日小镇] §r" + message));
    }

    static void news(ServerLevel level, String message) {
        for (var p : level.m_7654_().m_6846_().m_11314_()) say(p, message);
    }

    static boolean close(ServerPlayer player, BlockPos pos) {
        return pos != null && player.m_20275_(pos.m_123341_() + .5, pos.m_123342_() + .5,
                pos.m_123343_() + .5) <= 36;
    }

    static boolean allowed(ServerPlayer p, ServerLevel w) {
        return p.m_9236_() == w && !p.m_5833_() && p.m_6084_() && p.m_21205_().m_150930_(Items.f_42516_);
    }

    static void register(ServerPlayer player, BlockPos bell, boolean lettersOnly) {
        var level = player.f_8924_.m_129783_();
        var town = TownData.get(level);
        if (!allowed(player, level) || !close(player, bell) || !TownSites.bell(level, bell)) {
            say(player, "请手持纸站在主世界的钟旁登记。");
            return;
        }
        refresh(level, town);
        if (town.bell != null) {
            say(player, "全镇共用一处接待钟，位置在 " + TownSites.address(town.bell) + "。");
            return;
        }
        if (TownSites.platform(level, bell).isEmpty()) {
            say(player, "钟旁还没有能站人的地方。请留出平地和两格净空。");
            return;
        }
        town.bell = bell.m_7949_();
        town.lettersOnly = lettersOnly;
        if (town.day == Long.MIN_VALUE) town.firstDay = DailyRoll.day(level.m_46468_());
        town.m_77762_();
        refresh(level, town);
        news(level, "接待钟已登记在 " + TownSites.address(bell) + "。"
                + (lettersOnly ? "只接待约访。" : "天亮换班。") + "用 /wttown 查看来客簿。");
    }

    static void changeMode(ServerPlayer p, BlockPos bell, long requestedDay, boolean lettersOnly) {
        var w = p.f_8924_.m_129783_();
        var t = TownData.get(w);
        refresh(w, t);
        if (!allowed(p, w) || !close(p, bell) || !bell.equals(t.bell) || !TownSites.bell(w, bell)
                || t.day != requestedDay || t.lettersOnly == lettersOnly) {
            say(p, "接待安排已变化，请在钟旁重新打开来客簿。");
            return;
        }
        t.lettersOnly = lettersOnly;
        if (lettersOnly) {
            for (String id : t.riders) {
                UUID visitor = t.visitors.remove(id);
                if (visitor != null) retire(w, visitor);
            }
        }
        t.m_77762_();
        refresh(w, t);
        news(w, lettersOnly ? "小镇暂时只接待约访，普通旅客已离开。" : "普通旅客恢复来访，天亮换班。");
    }

    static void chooseBed(ServerPlayer player, BlockPos pos) {
        var level = player.f_8924_.m_129783_();
        var town = TownData.get(level);
        if (!allowed(player, level) || !close(player, pos)) return;
        var bed = TownSites.bed(level, pos);
        town.picks.remove(player.m_20148_());
        if (bed == null || town.homes.containsValue(bed)) {
            say(player, "床铺不完整、有人睡或已有居民。请另选一张空床。");
            return;
        }
        town.picks.put(player.m_20148_(), bed);
        say(player, "已选床位 " + TownSites.address(bed) + "。空出床边两格高的位置，再拿纸潜行右键来客。");
    }

    static void call(ServerPlayer player, BlockPos bell, String id, long requestedDay) {
        var level = player.f_8924_.m_129783_();
        var town = TownData.get(level);
        refresh(level, town);
        if (!allowed(player, level) || !close(player, bell) || !bell.equals(town.bell)
                || !TownSites.bell(level, bell) || town.day != requestedDay) {
            say(player, "请回到接待钟旁，拿纸重新打开今天的来客簿。");
            return;
        }
        if (!Guests.BOOK.specials().contains(id) || town.settled(level).contains(id)
                || !town.available(id) || !town.appointment.isEmpty()) {
            say(player, "这次约访已经变化，请重看来客簿。");
            return;
        }
        if (!TownNpc.prepareSkin(level, id)) {
            say(player, "来客的皮肤文件无法准备。请服主检查 WH 皮肤目录，约访名额已保留。");
            return;
        }
        town.appointment = id;
        town.m_77762_();
        refresh(level, town);
        String name = Guests.person(id).name();
        news(level, "已约 " + name + " 到访至明早。"
                + (town.visitors.containsKey(id) ? "可在接待钟旁见面。" : "请在钟旁再留一处空地。"));
    }

    static boolean present(ServerPlayer player, TownData town, String id, UUID guest) {
        var level = player.f_8924_.m_129783_();
        var entity = level.m_8791_(guest);
        return allowed(player, level) && guest.equals(town.visitors.get(id))
                && town.day == DailyRoll.day(level.m_46468_()) && TownSites.bell(level, town.bell)
                && entity instanceof CompanionEntity && entity.m_6084_()
                && entity.m_19880_().contains("wt_guest_" + id) && player.m_20280_(entity) <= 25
                && player.m_142582_(entity);
    }

    static void confirm(ServerPlayer player, String id, UUID guest, BlockPos selected) {
        var level = player.f_8924_.m_129783_();
        var town = TownData.get(level);
        if (!present(player, town, id, guest) || town.settled(level).contains(id) || !town.available(id)) {
            say(player, "来客已经离开或已被邀请。请拿纸在本人面前重新确认。");
            return;
        }
        if (selected == null || !selected.equals(town.picks.get(player.m_20148_()))
                || town.homes.containsValue(selected)) {
            say(player, "这处床位已经变化，请重新选一张空床。");
            return;
        }
        var room = TownSites.room(level, selected);
        if (room.isEmpty()) {
            say(player, "请检查床是否空闲、所在区块是否已加载，床边需要平地和两格净空。");
            return;
        }
        // A failed add must leave both the visitor and the bed free for another try.
        if (spawn(level, id, null, room) == null) {
            say(player, "暂时无法入住，原来客和床位均保留。请稍后再试。");
            return;
        }
        town.assign(level, id, selected);
        retire(level, guest);
        news(level, Guests.person(id).name() + " 在 " + TownSites.address(selected)
                + " 安了家。欢迎去串门！ /wttown 可查常住名册。");
    }

    private static CompanionEntity spawn(ServerLevel level, String id, BlockPos stop, List<BlockPos> room) {
        try {
            return TownNpc.spawn(level, id, stop, room);
        } catch (RuntimeException e) {
            LOG.error("WinterTown could not prepare guest {}", id, e);
            return null;
        }
    }

    private static void retire(ServerLevel w, UUID uuid) {
        Entity entity = w.m_8791_(uuid);
        if (entity instanceof CompanionEntity && entity.m_19880_().contains(TownNpc.TEMP)) {
            entity.m_146870_();
        } else if (entity == null) {
            // Drop WH's lookup, without requesting the old chunk. Stale saves are rejected on load.
            CompanionIndex.get(w.m_7654_()).remove(uuid);
        }
    }

    /** Called on interaction and once per two seconds. Work is bounded by four riders and one visitor. */
    static void refresh(ServerLevel w, TownData town) {
        var bell = town.bell;
        if (bell == null) return;
        long today = DailyRoll.day(w.m_46468_());
        boolean broken = w.m_46805_(bell) && !TownSites.bell(w, bell);
        if (town.day != today || broken) {
            town.visitors.values().forEach(uuid -> retire(w, uuid));
            town.visitors.clear();
            town.appointment = "";
            if (town.day != today) {
                if (today < town.firstDay) town.firstDay = today;
                var next = VisitorSchedule.advance(today, town.firstDay, town.day, town.riders,
                        Guests.TRAINS, town.settled(w));
                town.day = today;
                town.riders.clear();
                town.riders.addAll(next);
            }
            if (broken) town.bell = null;
            town.m_77762_();
        }
        if (broken || !w.m_46805_(bell)
                || !w.m_45914_(bell.m_123341_() + .5, bell.m_123342_() + .5, bell.m_123343_() + .5, 40)) return;
        if (town.lettersOnly && town.appointment.isEmpty()) return;
        var waiting = new ArrayList<String>(5);
        if (!town.lettersOnly) waiting.addAll(town.riders);
        if (!town.appointment.isEmpty()) waiting.add(town.appointment);
        waiting.removeAll(town.visitors.keySet());
        waiting.removeAll(town.homes.keySet());
        if (waiting.isEmpty()) return;
        waiting.removeAll(town.settled(w));
        if (waiting.isEmpty()) return;
        var places = TownSites.platform(w, bell);
        var occupied = new ArrayList<BlockPos>();
        for (UUID uid : town.visitors.values()) {
            var guest = w.m_8791_(uid);
            if (guest != null) occupied.add(guest.m_20183_());
        }
        for (String id : waiting) {
            if (places.isEmpty() || Guests.person(id) == null) break;
            // Prefer the corners of a seven-block square. Leave the cardinal
            // approaches to the bell free, even when an extra guest arrives later.
            places.sort(Comparator.comparingDouble(p -> cost(p, bell, occupied)));
            var pos = places.remove(0);
            var npc = spawn(w, id, pos, List.of());
            if (npc == null) continue;
            town.visitors.put(id, npc.m_20148_());
            town.m_77762_();
            occupied.add(pos);
        }
    }

    private static double cost(BlockPos p, BlockPos bell, List<BlockPos> occupied) {
        int dx = Math.abs(p.m_123341_() - bell.m_123341_());
        int dz = Math.abs(p.m_123343_() - bell.m_123343_());
        double cost = Math.abs(dx - 2) + Math.abs(dz - 2);
        if (dx == 0 || dz == 0) cost += 2;
        if (dx + dz < 3) cost += 12;
        for (var other : occupied) cost += 2 * Math.max(0, 12 - other.m_123331_(p));
        return cost;
    }

    private TownVisits() {}
}
