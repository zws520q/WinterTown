package town.winter.orders;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.StringTag;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.saveddata.SavedData;

/** World ownership and daily passenger manifest. Only the overworld's server thread writes this. */
final class TownData extends SavedData {
    static final ResourceLocation LEGACY = new ResourceLocation("wintertown_residents:placed");
    BlockPos bell;
    boolean lettersOnly;
    long firstDay;
    long day = Long.MIN_VALUE;
    final List<String> riders = new ArrayList<>();
    String appointment = "";
    final Map<String, UUID> visitors = new LinkedHashMap<>();
    final Map<String, BlockPos> homes = new LinkedHashMap<>();
    final Set<String> unlocked = new HashSet<>();
    // A paper selection neither reserves a bed nor survives a logout.
    final Map<UUID, BlockPos> picks = new HashMap<>();

    static TownData get(ServerLevel level) {
        return level.m_8895_().m_164861_(TownData::load, TownData::new, "wintertown_visitors");
    }

    static TownData load(CompoundTag root) {
        TownData t = new TownData();
        if (root.m_128425_("Bell", 4)) t.bell = BlockPos.m_122022_(root.m_128454_("Bell"));
        t.lettersOnly = root.m_128471_("LettersOnly");
        t.firstDay = root.m_128454_("FirstDay");
        t.day = root.m_128454_("Day");
        t.appointment = root.m_128461_("Appointment");
        readList(root, "Riders", t.riders);
        readList(root, "Letters", t.unlocked);
        CompoundTag guests = root.m_128469_("Visiting"), homes = root.m_128469_("Homes");
        for (var id : guests.m_128431_()) {
            if (guests.m_128403_(id)) t.visitors.put(id, guests.m_128342_(id));
        }
        for (var id : homes.m_128431_()) {
            if (homes.m_128425_(id, 4)) t.homes.put(id, BlockPos.m_122022_(homes.m_128454_(id)));
        }
        return t;
    }

    private static void readList(CompoundTag root, String key, java.util.Collection<String> dest) {
        var list = root.m_128437_(key, 8);
        for (int i = 0; i < list.size(); i++) dest.add(list.m_128778_(i));
    }

    private static ListTag strings(Iterable<String> items) {
        var list = new ListTag();
        items.forEach(item -> list.add(StringTag.m_129297_(item)));
        return list;
    }

    @Override public CompoundTag m_7176_(CompoundTag root) {
        if (bell != null) root.m_128356_("Bell", bell.m_121878_());
        root.m_128379_("LettersOnly", lettersOnly);
        root.m_128356_("FirstDay", firstDay);
        root.m_128356_("Day", day);
        root.m_128359_("Appointment", appointment);
        root.m_128365_("Riders", strings(riders));
        root.m_128365_("Letters", strings(unlocked));
        var guests = new CompoundTag();
        visitors.forEach(guests::m_128362_);
        root.m_128365_("Visiting", guests);
        var rooms = new CompoundTag();
        homes.forEach((id, pos) -> rooms.m_128356_(id, pos.m_121878_()));
        root.m_128365_("Homes", rooms);
        return root;
    }

    Set<String> settled(ServerLevel level) {
        var result = new HashSet<>(homes.keySet());
        var flags = level.m_7654_().m_129897_().m_78044_(LEGACY);
        for (var id : Guests.BOOK.specials()) {
            if (Guests.person(id).founder() && flags.m_128471_(id)) result.add(id);
        }
        return result;
    }

    void assign(ServerLevel level, String id, BlockPos bed) {
        homes.put(id, bed);
        picks.values().removeIf(bed::equals);
        visitors.remove(id);
        if (id.equals(appointment)) appointment = "";
        if (Guests.person(id).founder()) {
            var flags = level.m_7654_().m_129897_();
            var tag = flags.m_78044_(LEGACY);
            tag.m_128379_(id, true);
            flags.m_78046_(LEGACY, tag);
        }
        m_77762_();
    }

    boolean available(String id) {
        String gate = Guests.person(id).gate();
        return gate == null || "initial".equals(gate) || unlocked.contains(gate);
    }

    String visitorId(UUID uuid) {
        for (var entry : visitors.entrySet()) if (uuid.equals(entry.getValue())) return entry.getKey();
        return null;
    }
}
