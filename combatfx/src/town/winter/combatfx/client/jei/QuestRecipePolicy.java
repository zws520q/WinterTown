package town.winter.combatfx.client.jei;

import java.util.Collection;

final class QuestRecipePolicy {
    static boolean mapClick(boolean enabled, boolean left, boolean control, boolean editing) {
        return enabled && left && control && !editing;
    }

    static boolean detailClick(boolean enabled, boolean left, boolean editing, boolean bridgeAvailable) {
        return enabled && left && !editing && !bridgeAvailable;
    }

    static <T> T only(Collection<T> candidates) {
        return candidates.size() == 1 ? candidates.iterator().next() : null;
    }

    static boolean recipeCategory(String namespace) {
        return !namespace.equals("ftbquests") && !namespace.equals("ftbxmodcompat");
    }

    private QuestRecipePolicy() {}
}
