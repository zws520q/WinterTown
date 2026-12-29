package town.winter.combatfx;

import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Optional;
import java.util.function.Consumer;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraftforge.network.NetworkDirection;
import net.minecraftforge.network.NetworkRegistry;
import net.minecraftforge.network.PacketDistributor;
import net.minecraftforge.network.simple.SimpleChannel;

public final class CueNetwork {
    public static final int DODGE = 0, PARRY = 1, HIT = 2, VICTORY = 3, VITAL = 4, TELL = 5, MODE = 6;
    public static final int SOUND = 1, VISUAL = 2, CRITICAL = 4, REMOTE = 8;
    private static final String VERSION = "1";
    private static final int[] LENGTH = {35, 24, 24, 28, 23, 25, 22};
    private static SimpleChannel channel;
    private static Consumer<Cue> consumer = cue -> {};

    public record Cue(int kind, int flags, int sequence, int tick, long dimension, int subject, long pos,
                      int x, int y, int z, int yaw, int detail, int aux) {}

    private CueNetwork() {}

    public static long dimension(ResourceLocation id) {
        try {
            return ByteBuffer.wrap(MessageDigest.getInstance("SHA-256")
                    .digest(id.toString().getBytes(StandardCharsets.UTF_8))).getLong();
        } catch (NoSuchAlgorithmException impossible) {
            throw new IllegalStateException(impossible);
        }
    }

    static void register() {
        channel = NetworkRegistry.newSimpleChannel(new ResourceLocation(CombatFx.ID, "cue"),
                () -> VERSION, NetworkRegistry.acceptMissingOr(VERSION), NetworkRegistry.acceptMissingOr(VERSION));
        channel.registerMessage(0, Cue.class, CueNetwork::encode, CueNetwork::decode, (cue, context) -> {
            var ctx = context.get();
            if (cue.kind() >= 0) ctx.enqueueWork(() -> consumer.accept(cue));
            ctx.setPacketHandled(true);
        }, Optional.of(NetworkDirection.PLAY_TO_CLIENT));
    }

    public static void onClient(Consumer<Cue> receive) { consumer = receive; }

    public static boolean present(ServerPlayer player) {
        return channel != null && player.f_8906_ != null && channel.isRemotePresent(player.f_8906_.f_9742_);
    }

    public static void send(ServerPlayer p, Cue cue) {
        if (present(p)) channel.send(PacketDistributor.PLAYER.with(() -> p), cue);
    }

    private static void encode(Cue cue, FriendlyByteBuf b) {
        b.writeByte(cue.kind()).writeByte(cue.flags()).writeInt(cue.sequence()).writeInt(cue.tick())
                .writeLong(cue.dimension()).writeInt(cue.subject());
        switch (cue.kind()) {
            case DODGE -> b.writeLong(cue.pos()).writeByte(cue.x()).writeByte(cue.y()).writeByte(cue.z())
                    .writeByte(cue.yaw()).writeByte(cue.detail());
            case PARRY -> b.writeByte(cue.yaw()).writeByte(cue.detail());
            case HIT -> b.writeShort(cue.detail());
            case VICTORY -> b.writeInt(cue.detail()).writeByte(cue.x()).writeByte(cue.aux());
            case VITAL -> b.writeByte(cue.detail());
            case TELL -> b.writeByte(cue.detail()).writeShort(cue.aux());
            default -> { }
        }
    }

    private static Cue decode(FriendlyByteBuf b) {
        if (b.readableBytes() == 0) return invalid();
        int kind = b.readUnsignedByte();
        if (kind >= LENGTH.length || b.readableBytes() != LENGTH[kind] - 1) return invalid();
        int flags = b.readUnsignedByte();
        if ((flags & ~15) != 0) return invalid();
        int seq = b.readInt(), tick = b.readInt();
        long dim = b.readLong();
        int subject = b.readInt();
        long pos = 0;
        int x = 0, y = 0, z = 0, yaw = 0, detail = 0, aux = 0;
        switch (kind) {
            case DODGE -> {
                pos = b.readLong();
                x = b.readUnsignedByte();
                y = b.readUnsignedByte();
                z = b.readUnsignedByte();
                yaw = b.readUnsignedByte();
                detail = b.readUnsignedByte();
                if (detail > 1) return invalid();
            }
            case PARRY -> { yaw = b.readUnsignedByte(); detail = b.readUnsignedByte(); }
            case HIT -> { detail = b.readUnsignedShort(); if (detail < 1 || detail > 999) return invalid(); }
            case VICTORY -> { detail = b.readInt(); x = b.readUnsignedByte(); aux = b.readUnsignedByte(); }
            case VITAL -> { detail = b.readUnsignedByte(); if (detail > 2) return invalid(); }
            case TELL -> { detail = b.readUnsignedByte(); aux = b.readUnsignedShort(); if (detail != 1) return invalid(); }
            default -> { }
        }
        return new Cue(kind, flags, seq, tick, dim, subject, pos, x, y, z, yaw, detail, aux);
    }

    private static Cue invalid() { return new Cue(-1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0); }
}
