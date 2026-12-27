package town.winter.orders;

import com.creeperyang.contactquests.quest.task.ContactTask;
import com.withouthonor.npcs.common.storage.PlayerStateManager;
import dev.ftb.mods.ftbquests.quest.TeamData;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ClientboundSetActionBarTextPacket;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.fml.common.Mod;

/** Uses Forge 1.20.1 runtime (SRG) names. Delivery credit is event-driven. */
@Mod("wintertown_orders")
public final class TownOrders {
    public static void delivered(ServerPlayer player, TeamData team, ContactTask task, ItemStack stack, long accepted) {
        var order = OrderBook.BY_TASK.get(task.id);
        if (order == null || !order.resident().equals(task.getTargetAddressee())
                || !order.item().equals(BuiltInRegistries.f_257033_.m_7981_(stack.m_41720_()).toString())
                || accepted <= 0 || accepted > order.quantity()) return;

        // FTB's admin reload reads disk without flushing teams. Persist only a real
        // main-order increment so reload cannot reopen a paid order and credit it twice.
        team.saveIfChanged();
        PlayerStateManager.get(player.f_8924_).setFlag(player.m_20148_(), order.flag(), true);
        credit(player, order.resident(), order.faction(), (int) accepted);
        TownEvents.teamLetter(player);
    }

    static void credit(ServerPlayer player, String resident, String faction, int accepted) {
        int total = PlayerStateManager.get(player.f_8924_).addReputation(player.m_20148_(), faction, accepted);
        var text = Component.m_237110_("wintertown_orders.affinity", resident, accepted, total);
        player.f_8906_.m_9829_(new ClientboundSetActionBarTextPacket(text));
    }
}
