package town.winter.combatfx.dodge;

import java.util.Optional;
import java.util.function.Consumer;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraftforge.network.NetworkDirection;
import net.minecraftforge.network.NetworkRegistry;
import net.minecraftforge.network.PacketDistributor;
import net.minecraftforge.network.simple.SimpleChannel;
import town.winter.combatfx.CombatFx;

public final class DodgeNetwork {
    public static final int SYNC = 0, ACCEPTED = 1, REJECTED = 2, DISABLED = 3, REMOTE = 4;
    private static final String VERSION = "2";
    private static SimpleChannel channel;
    private static Consumer<View> receive = view -> {};

    public record Input(int session, int sequence, short x, short z, int budget) {}

    public record View(int kind, int entity, int session, int sequence, int tick, int charges, int limit,
                       int progress, int recharge, int cooldown, int action, short x, short z) {
        boolean valid() {
            return kind >= SYNC && kind <= REMOTE && charges >= 0 && charges <= limit
                    && limit <= DodgeState.MAX_CHARGES && recharge >= 12 && recharge <= 2400
                    && progress >= 0 && progress < recharge && cooldown <= DodgeState.INTERVAL
                    && action <= DodgeState.ACTION;
        }
    }

    private DodgeNetwork() {}

    public static void register() {
        channel = NetworkRegistry.newSimpleChannel(new ResourceLocation(CombatFx.ID, "dodge"),
                () -> VERSION, NetworkRegistry.acceptMissingOr(VERSION), NetworkRegistry.acceptMissingOr(VERSION));
        channel.registerMessage(0, Input.class, (packet, buffer) -> {
            buffer.writeInt(packet.session()).writeInt(packet.sequence()).writeShort(packet.x())
                    .writeShort(packet.z()).writeByte(packet.budget());
        }, buffer -> buffer.readableBytes() == 13 ? new Input(buffer.readInt(), buffer.readInt(),
                buffer.readShort(), buffer.readShort(), buffer.readUnsignedByte()) : new Input(0, 0, (short) 0, (short) 0, 255),
                (packet, context) -> {
                    var ctx = context.get();
                    var sender = ctx.getSender();
                    if (sender != null && packet.sequence() > 0 && packet.budget() <= DodgeState.BUFFER) {
                        ctx.enqueueWork(() -> DodgeServer.input(sender, packet));
                    }
                    ctx.setPacketHandled(true);
                }, Optional.of(NetworkDirection.PLAY_TO_SERVER));
        channel.registerMessage(1, View.class, DodgeNetwork::encode, DodgeNetwork::decode, (packet, context) -> {
            var ctx = context.get();
            if (packet.valid()) ctx.enqueueWork(() -> receive.accept(packet));
            ctx.setPacketHandled(true);
        }, Optional.of(NetworkDirection.PLAY_TO_CLIENT));
    }

    private static void encode(View view, FriendlyByteBuf b) {
        b.writeByte(view.kind()).writeInt(view.entity()).writeInt(view.session()).writeInt(view.sequence())
                .writeInt(view.tick()).writeByte(view.charges()).writeByte(view.limit()).writeShort(view.progress())
                .writeShort(view.recharge()).writeByte(view.cooldown()).writeByte(view.action())
                .writeShort(view.x()).writeShort(view.z());
    }

    private static View decode(FriendlyByteBuf b) {
        if (b.readableBytes() != 29) return new View(-1, 0, 0, 0, 0, 0, 0, 0, 24, 0, 0, (short) 0, (short) 0);
        return new View(b.readUnsignedByte(), b.readInt(), b.readInt(), b.readInt(), b.readInt(),
                b.readUnsignedByte(), b.readUnsignedByte(), b.readUnsignedShort(), b.readUnsignedShort(),
                b.readUnsignedByte(), b.readUnsignedByte(), b.readShort(), b.readShort());
    }

    public static void onClient(Consumer<View> receiver) { receive = receiver; }
    public static void request(Input packet) { channel.sendToServer(packet); }

    public static boolean present(ServerPlayer player) {
        return channel != null && player.f_8906_ != null && channel.isRemotePresent(player.f_8906_.f_9742_);
    }

    static void send(ServerPlayer player, View view) {
        if (present(player)) channel.send(PacketDistributor.PLAYER.with(() -> player), view);
    }

    static void showTracking(ServerPlayer owner, View view) {
        for (var viewer : net.combatroll.fabricmc.fabric.api.networking.v1.PlayerLookup.tracking(owner)) {
            if (viewer != owner) send(viewer, view);
        }
    }
}
