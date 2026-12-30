package town.winter.combatfx.mixin.client.jei;

import dev.ftb.mods.ftbquests.client.gui.quests.TaskButton;
import dev.ftb.mods.ftbquests.quest.task.Task;
import dev.ftb.mods.ftblibrary.ui.input.MouseButton;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import town.winter.combatfx.client.jei.QuestRecipeClicks;

@Mixin(value = TaskButton.class, remap = false)
abstract class QuestRecipeDetailMixin {
    @Shadow Task task;

    @Inject(method = "onClicked", at = @At("HEAD"), cancellable = true)
    private void combatfx$openDetailRecipe(MouseButton button, CallbackInfo callback) {
        if (QuestRecipeClicks.detail(task, button)) callback.cancel();
    }
}
