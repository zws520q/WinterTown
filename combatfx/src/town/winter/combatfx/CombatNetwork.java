package town.winter.combatfx;

import java.util.Optional;
import java.util.function.Consumer;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraftforge.network.NetworkDirection;
import net.minecraftforge.network.NetworkRegistry;
import net.minecraftforge.network.PacketDistributor;
import net.minecraftforge.network.simple.SimpleChannel;

public final class CombatNetwork {
    public static final String VERSION = "1";
    public static final int RESCUE = 0;
    public static final int CANCEL = 1;
    public static final int RESCUED = 2;
    public static final int LICH_CHIP = 3;
    public static final int LICH_BREAK = 4;
    public static final int IGNIS = 5;
    public static final int WHALE = 6;
    public static final int MINISTER = 7;
    public static final int GUARDIAN = 8;
    public static final int HYDRA = 9;
    public static final int BOSS_SCALE = 10;
    private static SimpleChannel channel;
    private static volatile Consumer<Signal> clientReceiver = signal -> {};

    private CombatNetwork() {}

    public record Signal(int kind, int subject, int data) {}

    static void register() {
        channel = NetworkRegistry.newSimpleChannel(new ResourceLocation(CombatFx.ID, "feedback"),
                () -> VERSION, NetworkRegistry.acceptMissingOr(VERSION), NetworkRegistry.acceptMissingOr(VERSION));
        channel.registerMessage(0, Signal.class, (signal, buffer) -> {
            buffer.m_130130_(signal.kind());
            buffer.m_130130_(signal.subject());
            buffer.m_130130_(signal.data());
        }, buffer -> new Signal(buffer.m_130242_(), buffer.m_130242_(), buffer.m_130242_()),
                (signal, context) -> {
                    var ctx = context.get();
                    if (signal.kind() >= RESCUE && signal.kind() <= BOSS_SCALE) {
                        ctx.enqueueWork(() -> clientReceiver.accept(signal));
                    }
                    ctx.setPacketHandled(true);
                }, Optional.of(NetworkDirection.PLAY_TO_CLIENT));
    }

    public static void receiveOnClient(Consumer<Signal> receiver) {
        clientReceiver = receiver;
    }

    public static boolean present(ServerPlayer player) {
        return channel != null && player.f_8906_ != null
                && channel.isRemotePresent(player.f_8906_.f_9742_);
    }

    public static void send(ServerPlayer player, Signal signal) {
        if (present(player)) channel.send(PacketDistributor.PLAYER.with(() -> player), signal);
    }
}
