package town.winter.orders.mixin;

import com.withouthonor.npcs.common.dialogue.Placeholders;
import com.withouthonor.npcs.common.dialogue.condition.DialogueCondition;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import town.winter.orders.DailyOrders;

@Mixin(value = Placeholders.class, remap = false)
abstract class DailyDialogueMixin {
    // Only render the extra resident page. Never run a command or edit the shared graph.
    @Inject(method = "apply(Ljava/lang/String;Lcom/withouthonor/npcs/common/dialogue/condition/"
            + "DialogueCondition$Context;)Ljava/lang/String;", at = @At("HEAD"), cancellable = true)
    private static void wintertown$dailyPage(String page, DialogueCondition.Context context,
                                            CallbackInfoReturnable<String> result) {
        if (page != null && page.startsWith("{wintertown_daily:") && context.player() != null) {
            String text = DailyOrders.page(context.player(), page);
            if (text != null) result.setReturnValue(text);
        }
    }
}
