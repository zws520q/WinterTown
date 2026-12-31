package town.winter.combatfx;

import com.google.gson.JsonParser;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Map;
import java.util.Optional;
import java.util.function.Consumer;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraftforge.network.NetworkDirection;
import net.minecraftforge.network.NetworkRegistry;
import net.minecraftforge.network.PacketDistributor;
import net.minecraftforge.network.simple.SimpleChannel;

public final class StoryNetwork {
    public record Line(String id, String title, String subtitle, boolean important, boolean dimension) {}
    public record Notice(String id, long dimension) {}
    private static final Map<String, Line> LINES = new HashMap<>();
    private static final Map<String, String> TRIGGERS = new HashMap<>();
    private static SimpleChannel channel;
    private static Consumer<Notice> receive = notice -> {};

    private StoryNetwork() {}

    static void register() {
        var resource = "/assets/wintertown_combatfx/story/cinematic_subtitles.json";
        try (var input = StoryNetwork.class.getResourceAsStream(resource);
             var reader = new InputStreamReader(input, StandardCharsets.UTF_8)) {
            var data = JsonParser.parseReader(reader).getAsJsonObject();
            load(data.getAsJsonArray("dimensions"), "trigger_dimension", true, true, 9);
            load(data.getAsJsonArray("boss_encounters"), "entity_id", true, false, 21);
            load(data.getAsJsonArray("moments"), "trigger_event", false, false, 6);
        } catch (Exception failure) {
            throw new IllegalStateException("Invalid CombatFX cinematic subtitle manifest", failure);
        }
        String protocol = "1";
        channel = NetworkRegistry.newSimpleChannel(new ResourceLocation(CombatFx.ID, "story"),
                () -> protocol, NetworkRegistry.acceptMissingOr(protocol), NetworkRegistry.acceptMissingOr(protocol));
        channel.registerMessage(0, Notice.class, (notice, buf) -> {
            buf.m_130070_(notice.id());
            buf.writeLong(notice.dimension());
        }, StoryNetwork::decode, (notice, context) -> {
            var ctx = context.get();
            if (LINES.containsKey(notice.id())) ctx.enqueueWork(() -> receive.accept(notice));
            ctx.setPacketHandled(true);
        }, Optional.of(NetworkDirection.PLAY_TO_CLIENT));
        CombatFx.LOG.info("CombatFX 0.5.0 story ready: {} cinematic subtitle triggers", LINES.size());
    }

    private static void load(com.google.gson.JsonArray rows, String triggerKey,
                             boolean important, boolean dimension, int count) {
        if (rows.size() != count) throw new IllegalArgumentException(triggerKey);
        for (var item : rows) {
            var row = item.getAsJsonObject();
            var line = new Line(row.get("id").getAsString(), row.get("title").getAsString(),
                    row.get("subtitle").getAsString(), important, dimension);
            String trigger = row.get(triggerKey).getAsString();
            if (LINES.putIfAbsent(line.id(), line) != null || TRIGGERS.putIfAbsent(trigger, line.id()) != null)
                throw new IllegalArgumentException(line.id());
        }
    }

    private static Notice decode(FriendlyByteBuf buf) {
        return new Notice(buf.m_130136_(64), buf.readLong());
    }

    public static Line line(String id) { return LINES.get(id); }
    public static String trigger(String event) { return TRIGGERS.get(event); }
    public static void onClient(Consumer<Notice> callback) { receive = callback; }

    public static boolean send(ServerPlayer player, String id) {
        if (channel == null || player.f_8906_ == null || !channel.isRemotePresent(player.f_8906_.f_9742_))
            return false;
        channel.send(PacketDistributor.PLAYER.with(() -> player),
                new Notice(id, CueNetwork.dimension(player.m_9236_().m_46472_().m_135782_())));
        return true;
    }
}
