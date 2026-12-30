package town.winter.combatfx.client.jei;

import java.util.List;
import mezz.jei.api.IModPlugin;
import mezz.jei.api.JeiPlugin;
import mezz.jei.api.constants.VanillaTypes;
import mezz.jei.api.recipe.RecipeIngredientRole;
import mezz.jei.api.runtime.IJeiRuntime;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;

@JeiPlugin
public final class QuestJeiPlugin implements IModPlugin {
    enum Result { UNAVAILABLE, NO_RECIPE, OPENED }

    private static volatile IJeiRuntime runtime;

    @Override
    public ResourceLocation getPluginUid() {
        return new ResourceLocation("wintertown_combatfx", "quest_recipes");
    }

    @Override
    public void onRuntimeAvailable(IJeiRuntime current) {
        runtime = current;
    }

    @Override
    public void onRuntimeUnavailable() {
        runtime = null;
    }

    static Result show(ItemStack stack) {
        var current = runtime;
        if (current == null) return Result.UNAVAILABLE;

        var focus = current.getJeiHelpers().getFocusFactory()
                .createFocus(RecipeIngredientRole.OUTPUT, VanillaTypes.ITEM_STACK, stack);
        var recipes = current.getRecipeManager();
        var focuses = List.of(focus);
        // A task or reward entry can mention this item without having a recipe for it.
        boolean found = recipes.createRecipeCategoryLookup().limitFocus(focuses).get()
                .map(category -> category.getRecipeType())
                .filter(type -> QuestRecipePolicy.recipeCategory(type.getUid().m_135827_()))
                .anyMatch(type -> recipes.createRecipeLookup(type).limitFocus(focuses).get().findAny().isPresent());
        if (!found) return Result.NO_RECIPE;

        current.getRecipesGui().show(focus);
        return Result.OPENED;
    }
}
