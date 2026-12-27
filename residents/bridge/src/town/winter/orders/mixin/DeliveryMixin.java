package town.winter.orders.mixin;

import com.creeperyang.contactquests.quest.task.ContactTask;
import dev.ftb.mods.ftbquests.quest.ServerQuestFile;
import dev.ftb.mods.ftbquests.quest.TeamData;
import dev.ftb.mods.ftbquests.quest.task.Task;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;
import town.winter.orders.TownOrders;

@Mixin(value = ContactTask.class, remap = false)
abstract class DeliveryMixin {
    // CQ 2.4.0 runs a real, immediate submission inside withPlayerContext(sender).
    // This single call site is skipped for previews, invalid items and full tasks.
    @Redirect(method = "insert(Ldev/ftb/mods/ftbquests/quest/TeamData;"
            + "Lnet/minecraft/world/item/ItemStack;ZZ)Lnet/minecraft/world/item/ItemStack;",
            at = @At(value = "INVOKE", target = "Ldev/ftb/mods/ftbquests/quest/TeamData;"
                    + "addProgress(Ldev/ftb/mods/ftbquests/quest/task/Task;J)V"),
            require = 1, allow = 1, remap = false)
    private void wintertown$record(TeamData team, Task task, long amount, TeamData context,
                                   ItemStack stack, boolean simulate, boolean checkItem) {
        var player = team.getFile() instanceof ServerQuestFile file ? file.getCurrentPlayer() : null;
        long before = team.getProgress(task);
        team.addProgress(task, amount);
        long accepted = team.getProgress(task) - before;
        if (player != null && task instanceof ContactTask delivery && accepted > 0 && accepted <= amount) {
            TownOrders.delivered(player, team, delivery, stack, accepted);
        }
    }
}
