package town.winter.orders;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.withouthonor.npcs.common.dialogue.DialogueGraph;
import com.withouthonor.npcs.common.entity.CompanionEntity;
import com.withouthonor.npcs.common.profile.CompanionProfile;
import com.withouthonor.npcs.common.reputation.Faction;
import com.withouthonor.npcs.common.reputation.FactionRegistry;
import com.withouthonor.npcs.common.storage.DialogueManager;
import com.withouthonor.npcs.common.storage.ProfileManager;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.Arrays;
import java.util.List;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.TagParser;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.storage.LevelResource;

/** WH owns its normal profiles, dialogue files and faction store. No edits to exported worlds. */
final class TownNpc {
    static final String TEMP = "wt_visitor";

    // Only the guestbook's approved PNG can be installed. WH serves it to both kinds
    // of client by filename. Never read a launcher profile or overwrite a world's file.
    static boolean prepareSkin(ServerLevel level, String id) {
        String file = Guests.person(id).skin();
        if (!file.endsWith(".png")) return true;
        var path = level.m_7654_().m_129843_(LevelResource.f_78182_).resolve("wh_npcs/skins").resolve(file);
        try (var in = TownNpc.class.getResourceAsStream(file)) {
            if (in == null) throw new IOException("Missing bundled skin " + file);
            if (Files.exists(path)) {
                if (Files.size(path) > 524288 || !Arrays.equals(Files.readAllBytes(path), in.readAllBytes()))
                    throw new IOException("Existing WH skin differs at " + path);
            } else {
                Files.createDirectories(path.getParent());
                Files.copy(in, path);
            }
            return true;
        } catch (IOException error) {
            System.getLogger("WinterTown").log(System.Logger.Level.WARNING,
                    "Could not prepare local skin for " + id, error);
            return false;
        }
    }

    private static void publish(JsonObject graph) {
        var manager = DialogueManager.get();
        String id = graph.get("id").getAsString();
        if (manager.get(id) == null && !manager.save(DialogueGraph.fromJson(graph))) {
            throw new IllegalStateException("Could not save dialogue " + id);
        }
    }

    private static JsonObject node(String line, String... pairs) {
        var result = new JsonObject();
        var pages = new JsonArray();
        pages.add(line);
        result.add("pages", pages);
        var choices = new JsonArray();
        for (int i = 0; i < pairs.length; i += 2) {
            var choice = new JsonObject();
            choice.addProperty("text", pairs[i]);
            choice.addProperty("next", pairs[i + 1]);
            choice.add("actions", new JsonArray());
            choices.add(choice);
        }
        result.add("choices", choices);
        return result;
    }

    private static String publishStory(String id, Guests.Person person, boolean living) {
        String key = (living ? "wt_life_" : "wt_trip_") + id;
        var graph = new JsonObject();
        graph.addProperty("format", 2);
        graph.addProperty("id", key);
        graph.addProperty("start", "hello");
        var nodes = new JsonObject();
        String subject = person.story() == null ? "在路上碰到了什么？" : "聊聊《" + person.story() + "》吧。";
        String question = living ? "在镇上过得怎么样？" : "想在这里住下吗？";
        nodes.add("hello", node(person.quote(), subject, "story", question, "home"));
        nodes.add("story", node(person.encounter(), "我还想问问别的。", "hello"));
        String detail = living ? person.settled() : "你愿意给我留个住处吗？我会在这里等到天亮。"
                + "\n主手拿纸，潜行右键一张空床，再用同样的方式点我，当面确认。";
        nodes.add("home", node(detail + "\n喜欢的东西 · " + person.favorite()));
        graph.add("nodes", nodes);
        publish(graph);
        return key;
    }

    private static JsonObject guestProfile(String id, Guests.Person person, boolean living) {
        String key = publishStory(id, person, living);
        var profile = new JsonObject();
        profile.addProperty("format", 2);
        profile.addProperty("name", person.name());
        profile.addProperty("title", living ? person.title() : "来客 · " + person.title());
        profile.addProperty("show_title", true);
        profile.addProperty("name_display", "always");
        profile.addProperty("combat_preset", "passive");
        profile.addProperty("attackable", false);
        profile.addProperty("move_speed", 0.25);
        var entry = new JsonObject();
        entry.addProperty("dialogue", key);
        entry.add("conditions", new JsonArray());
        var entries = new JsonArray();
        entries.add(entry);
        profile.add("entry_points", entries);
        return profile;
    }

    private static JsonObject orderProfile(String id, Guests.Person person) {
        var data = person.profile().deepCopy();
        var registry = FactionRegistry.get();
        var faction = Faction.fromJson(person.faction().deepCopy());
        var previous = registry.byId(faction.getId());
        if (previous == null) registry.put(faction);
        else if (!previous.getName().equals(person.name())) {
            throw new IllegalStateException("Conflicting faction " + faction.getId());
        }
        if (!person.founder()) publishStory(id, person, true);
        person.dialogues().entrySet().forEach(pair -> publish(pair.getValue().getAsJsonObject()));
        return data;
    }

    private static UUID homeId(String id, BlockPos first) {
        return UUID.nameUUIDFromBytes(("wintertown/v1/" + id + "/home/" + first.m_121878_())
                .getBytes(StandardCharsets.UTF_8));
    }

    /** Version 0.3 placed a resident beside either half of the registered bed.
     * Check those possible profile IDs once, without loading the room or walking the world. */
    static void upgradeHomes(ServerLevel level) {
        var town = TownData.get(level);
        var manager = ProfileManager.get();
        for (String id : Guests.BOOK.specials()) {
            var bed = town.homes.get(id);
            var person = Guests.person(id);
            if (bed != null || id.equals(town.appointment)) prepareSkin(level, id);
            if (bed == null || person.founder() || !person.takesOrders()) continue;
            for (int x = -2; x <= 2; x++) {
                for (int z = -2; z <= 2; z++) {
                    int steps = Math.abs(x) + Math.abs(z);
                    if (steps == 0 || steps > 2) continue;
                    var old = manager.get(homeId(id, bed.m_7918_(x, 0, z)));
                    if (old == null || !person.name().equals(old.getName()) || old.getFaction() != null) continue;
                    var entries = old.getEntryPoints();
                    if (entries.size() != 1 || !("wt_life_" + id).equals(entries.get(0).getDialogueId())
                            || !entries.get(0).getConditions().isEmpty() || entries.get(0).getIndicator() != null) continue;
                    try {
                        var data = orderProfile(id, person);
                        data.addProperty("id", old.getId().toString());
                        var template = CompanionProfile.fromJson(data);
                        // WH looks up these fields on the live profile. No respawn or skin/AI reset.
                        entries.clear();
                        entries.addAll(template.getEntryPoints());
                        old.setFaction(template.getFaction());
                        manager.save(old);
                    } catch (RuntimeException problem) {
                        System.getLogger("WinterTown").log(System.Logger.Level.WARNING,
                                "Could not upgrade WH order profile " + id + " at " + bed, problem);
                    }
                }
            }
        }
    }

    private static UUID profile(String id, Guests.Person person, List<BlockPos> room) {
        boolean living = !room.isEmpty();
        var uid = living ? homeId(id, room.get(0))
                : UUID.nameUUIDFromBytes(("wintertown/v1/" + id + "/visitor").getBytes(StandardCharsets.UTF_8));
        var manager = ProfileManager.get();
        if (manager.get(uid) != null) return uid;
        var data = living && person.takesOrders() ? orderProfile(id, person) : guestProfile(id, person, living);
        data.addProperty("id", uid.toString());
        data.addProperty("skin_player_name", person.skin().endsWith(".png") ? person.skin() : "default:" + person.skin());
        data.addProperty("schedule_enabled", room.size() > 1);
        data.addProperty("schedule_global", false);
        data.addProperty("schedule_walk", 8);
        var route = new JsonArray();
        for (int i = 0; i < room.size(); i++) {
            var p = room.get(i);
            var step = new JsonObject();
            step.addProperty("name", List.of("出门", "午休", "归家").get(i));
            step.addProperty("time", 360 + 360 * i + Math.floorMod(id.hashCode(), 45));
            step.addProperty("x", p.m_123341_());
            step.addProperty("y", p.m_123342_());
            step.addProperty("z", p.m_123343_());
            step.addProperty("dim", "minecraft:overworld");
            step.addProperty("radius", 0);
            step.addProperty("pose", "");
            step.addProperty("no_path", "wait");
            step.addProperty("no_path_sec", 30);
            route.add(step);
        }
        data.add("schedule", route);
        manager.save(CompanionProfile.fromJson(data));
        return uid;
    }

    private static String leather(String type, int color) {
        return "{id:'minecraft:leather_" + type + "',Count:1b,tag:{display:{color:" + color + "}}}";
    }

    /** Exactly one of the two contexts is used. Guests have no schedule or path search. */
    static CompanionEntity spawn(ServerLevel w, String id, BlockPos stop, List<BlockPos> room) {
        var person = Guests.person(id);
        boolean living = !room.isEmpty();
        var pid = profile(id, person, room);
        BlockPos p = living ? room.get(0) : stop;
        int x = p.m_123341_(), y = p.m_123342_(), z = p.m_123343_();
        int coat = Integer.parseInt(person.color(), 16);
        String hat = person.hat() && !person.founder() ? leather("helmet", coat) : "{}";
        String jacket = person.skin().endsWith(".png") ? "{}" : leather("chestplate", coat);
        String outfit = "HandItems:[{id:'" + person.hand() + "',Count:1b},{}],HandDropChances:[0f,0f],"
                + "ArmorItems:[{},{}, " + jacket + "," + hat + "],"
                + "ArmorDropChances:[0f,0f,0f,0f]";
        CompoundTag tag;
        try {
            tag = TagParser.m_129359_("{id:'wh_npcs:companion',Invulnerable:1b,PersistenceRequired:1b,"
                    + "OriginDim:'minecraft:overworld',OriginPos:[I;" + x + "," + y + "," + z + "],"
                    + "PlaceDim:'minecraft:overworld',PlaceX:" + (x + .5) + "d,PlaceY:" + y + "d,PlaceZ:"
                    + (z + .5) + "d," + outfit + "}");
        } catch (com.mojang.brigadier.exceptions.CommandSyntaxException bad) {
            throw new IllegalStateException("Invalid NPC template for " + id, bad);
        }
        tag.m_128362_("ProfileId", pid);
        if (!(EntityType.m_20642_(tag, w).orElse(null) instanceof CompanionEntity npc)) {
            throw new IllegalStateException("WH companion is unavailable");
        }
        var bell = living ? null : TownData.get(w).bell;
        float yaw = bell == null ? 0 : (float) Math.toDegrees(Math.atan2(
                x - bell.m_123341_(), bell.m_123343_() - z));
        npc.m_7678_(x + .5, y, z + .5, yaw, 0);
        npc.m_5616_(yaw);
        npc.m_5618_(yaw);
        npc.m_6593_(Component.m_237113_(person.name()));
        npc.m_20049_((living ? "wt_resident_" : "wt_guest_") + id);
        if (!living) npc.m_20049_(TEMP);
        npc.m_21557_(!living);
        npc.m_21530_();
        return w.m_7967_(npc) ? npc : null;
    }

    private TownNpc() {}
}
