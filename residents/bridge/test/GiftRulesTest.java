package town.winter.orders;

/** Independent calls for different players, including day zero, skipped days and rollback. */
public final class GiftRulesTest {
    public static void main(String[] args) {
        long none = GiftRules.UNSENT;
        assert GiftRules.lastDay(null) == none && GiftRules.lastDay("") == none;
        assert GiftRules.available(none, 0) && !GiftRules.available(none, -1);
        assert GiftRules.pointsFor("minecraft:amethyst_shard") == 2;
        assert GiftRules.pointsFor("minecraft:lilac") == 2;
        assert GiftRules.pointsFor("minecraft:cookie") == 1;
        for (String other : new String[]{"minecraft:paper", "minecraft:diamond", "other:cookie", "minecraft:air", ""}) {
            assert GiftRules.pointsFor(other) == 0;
        }
        long first = GiftRules.lastDay("0");
        assert !GiftRules.available(first, 0) && GiftRules.available(none, 0);
        assert GiftRules.available(first, 1) && GiftRules.available(first, 30);
        assert !GiftRules.available(GiftRules.lastDay("100"), 99);
        assert !GiftRules.available(GiftRules.lastDay("100"), 100);
        assert GiftRules.available(GiftRules.lastDay("100"), 101);
        for (var broken : new String[]{"?", "-1", "1|0", "9223372036854775808"}) {
            assert !GiftRules.available(GiftRules.lastDay(broken), Long.MAX_VALUE);
        }
        System.out.println("Gift rules OK");
    }
}
