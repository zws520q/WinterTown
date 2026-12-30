package town.winter.combatfx.client.jei;

import java.util.List;

public final class QuestRecipePolicyTest {
    public static void main(String[] args) {
        for (int mask = 0; mask < 16; mask++) {
            boolean enabled = (mask & 1) != 0;
            boolean left = (mask & 2) != 0;
            boolean controlOrEditing = (mask & 4) != 0;
            boolean editingOrBridge = (mask & 8) != 0;
            assert QuestRecipePolicy.mapClick(enabled, left, controlOrEditing, editingOrBridge) == (mask == 7);
            assert QuestRecipePolicy.detailClick(enabled, left, controlOrEditing, editingOrBridge) == (mask == 3);
        }

        assert QuestRecipePolicy.only(List.of()) == null;
        assert QuestRecipePolicy.only(List.of("item")).equals("item");
        assert QuestRecipePolicy.only(List.of("item", "checkmark")) == null;
        assert QuestRecipePolicy.only(List.of("item", "other item")) == null;
        assert QuestRecipePolicy.recipeCategory("minecraft");
        assert QuestRecipePolicy.recipeCategory("farmersdelight");
        assert !QuestRecipePolicy.recipeCategory("ftbquests");
        assert !QuestRecipePolicy.recipeCategory("ftbxmodcompat");
    }
}
