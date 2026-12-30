package town.winter.combatfx.client.jei;

import dev.ftb.mods.ftbquests.FTBQuests;
import dev.ftb.mods.ftbquests.client.ClientQuestFile;
import dev.ftb.mods.ftbquests.quest.Quest;
import dev.ftb.mods.ftbquests.quest.task.ItemTask;
import dev.ftb.mods.ftbquests.quest.task.Task;
import dev.ftb.mods.ftblibrary.ui.Widget;
import dev.ftb.mods.ftblibrary.ui.input.MouseButton;
import dev.ftb.mods.ftblibrary.icon.Icons;
import dev.ftb.mods.ftbquests.client.gui.CustomToast;
import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.ItemStack;
import town.winter.combatfx.client.ClientOptions;

public final class QuestRecipeClicks {
    public static boolean map(Quest quest, MouseButton button) {
        var file = (ClientQuestFile) quest.getQuestFile();
        if (!QuestRecipePolicy.mapClick(ClientOptions.questRecipeShortcuts(), button.isLeft(),
                Widget.isCtrlKeyDown(), file.canEdit())) return false;

        var team = file.selfTeamData;
        if (!quest.isVisible(team) || (quest.hideDetailsUntilStartable() && !team.canStartTasks(quest))) return false;
        return open(QuestRecipePolicy.only(quest.getTasks()));
    }

    public static boolean detail(Task task, MouseButton button) {
        if (!QuestRecipePolicy.detailClick(ClientOptions.questRecipeShortcuts(), button.isLeft(),
                task.getQuestFile().canEdit(), FTBQuests.getRecipeModHelper().isRecipeModAvailable())) return false;
        return open(task);
    }

    private static boolean open(Task task) {
        if (!(task instanceof ItemTask item) || !item.isValid() || item.consumesResources()) return false;
        ItemStack stack = QuestRecipePolicy.only(item.getValidDisplayItems());
        if (stack == null || stack.m_41619_()) return false;

        return switch (QuestJeiPlugin.show(stack)) {
            case OPENED -> true;
            case UNAVAILABLE -> false;
            case NO_RECIPE -> {
                // Keep the original click, including FTB Quests' item candidate/details panel.
                Minecraft.m_91087_().m_91300_().m_94922_(new CustomToast(
                        Component.m_237115_("wintertown_combatfx.quest_recipe.none"),
                        Icons.INFO, stack.m_41786_()));
                yield false;
            }
        };
    }

    private QuestRecipeClicks() {}
}
