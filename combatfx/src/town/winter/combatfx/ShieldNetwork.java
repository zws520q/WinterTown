package town.winter.combatfx;

import java.util.Optional;
import java.util.function.Consumer;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraftforge.network.NetworkDirection;
import net.minecraftforge.network.NetworkRegistry;
import net.minecraftforge.network.PacketDistributor;
import net.minecraftforge.network.simple.SimpleChannel;

public final class ShieldNetwork {
    public static final int IGNIS_CRACK = 11;
    private static SimpleChannel channel;
    private static volatile Consumer<Feedback> clientReceiver = feedback -> {};

    public record Feedback(long sequence, int kind, int subject, int data) {}

    private ShieldNetwork() {}

    static void register() {
        channel = NetworkRegistry.newSimpleChannel(new ResourceLocation(CombatFx.ID, "boss_shield"),
                () -> "1", NetworkRegistry.acceptMissingOr("1"), NetworkRegistry.acceptMissingOr("1"));
        channel.registerMessage(0, Feedback.class, (feedback, buffer) -> {
            buffer.writeLong(feedback.sequence());
            buffer.m_130130_(feedback.kind());
            buffer.m_130130_(feedback.subject());
            buffer.m_130130_(feedback.data());
        }, buffer -> new Feedback(buffer.readLong(), buffer.m_130242_(), buffer.m_130242_(), buffer.m_130242_()),
                (feedback, context) -> {
                    var ctx = context.get();
                    ctx.enqueueWork(() -> clientReceiver.accept(feedback));
                    ctx.setPacketHandled(true);
                }, Optional.of(NetworkDirection.PLAY_TO_CLIENT));
    }

    public static void receiveOnClient(Consumer<Feedback> receiver) {
        clientReceiver = receiver;
    }

    public static boolean present(ServerPlayer player) {
        return channel != null && player.f_8906_ != null
                && channel.isRemotePresent(player.f_8906_.f_9742_);
    }

    public static void send(ServerPlayer player, Feedback feedback) {
        channel.send(PacketDistributor.PLAYER.with(() -> player), feedback);
    }
}
