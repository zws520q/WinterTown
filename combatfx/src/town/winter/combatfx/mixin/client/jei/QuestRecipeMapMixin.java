package town.winter.combatfx.mixin.client.jei;

import dev.ftb.mods.ftbquests.client.gui.quests.QuestButton;
import dev.ftb.mods.ftbquests.quest.Quest;
import dev.ftb.mods.ftbquests.quest.QuestObject;
import dev.ftb.mods.ftblibrary.ui.input.MouseButton;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import town.winter.combatfx.client.jei.QuestRecipeClicks;

@Mixin(value = QuestButton.class, remap = false)
abstract class QuestRecipeMapMixin {
    @Shadow protected abstract QuestObject theQuestObject();

    @Inject(method = "onClicked", at = @At("HEAD"), cancellable = true)
    private void combatfx$openMapRecipe(MouseButton button, CallbackInfo callback) {
        // FTB Library has already picked the clickable widget. Quest links have their own object.
        if (theQuestObject() instanceof Quest quest && QuestRecipeClicks.map(quest, button)) callback.cancel();
    }
}
