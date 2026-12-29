package town.winter.combatfx;

import town.winter.combatfx.server.BossTransitions;

import static town.winter.combatfx.CombatNetwork.*;

public final class CombatFxTest {
    private static int assertions;
    public static void main(String[] args) {
        near(.5, FxMath.amplitude(0));
        near(.5, FxMath.amplitude(.4));
        near(1, FxMath.amplitude(.75));
        near(2, FxMath.amplitude(1));
        near(1.5, FxMath.frequency(.575));
        near(2.75, FxMath.frequency(.875));
        near(3.5, FxMath.frequency(1));
        equal(0xa9e6b5, FxMath.rescueColor(.4));
        equal(0xc7e5b5, FxMath.rescueColor(.75));
        equal(0xebd99c, FxMath.rescueColor(1));
        near(.5, FxMath.fade(60, 120, 530, 350));
        near(1, FxMath.fade(650, 120, 530, 350));
        near(.5, FxMath.fade(825, 120, 530, 350));
        near(0, FxMath.fade(1000, 120, 530, 350));
        near(1, FxMath.rebound(0));
        near(0, FxMath.rebound(220));
        near(0, FxMath.wave(240, 240, 7, Math.PI / 2));
        for (int i = 6; i > 1; i--) equal(LICH_CHIP, BossTransitions.LICH.transition(i, i - 1));
        equal(LICH_BREAK, BossTransitions.LICH.transition(1, 0));
        equal(-1, BossTransitions.LICH.transition(0, 6));
        equal(IGNIS, BossTransitions.WARMONGER.transition(0, 1));
        equal(-1, BossTransitions.WARMONGER.transition(1, 1));
        equal(WHALE, BossTransitions.AERWHALE.transition(0, 60));
        equal(-1, BossTransitions.AERWHALE.transition(60, 59));
        equal(MINISTER, BossTransitions.MINISTRY.transition(1, 0));
        equal(GUARDIAN, BossTransitions.ENDER_GUARDIAN.transition(0, 1));
        equal(HYDRA, BossTransitions.HYDRA_HEADS.transition(4, 3));
        equal(2, BossTransitions.HYDRA_HEADS.payload(5, 3));
        equal(-1, BossTransitions.HYDRA_HEADS.transition(3, 4));
        equal(1, BossTransitions.ignisBlastFrame(24, 25) ? 1 : 0);
        equal(0, BossTransitions.ignisBlastFrame(25, 26) ? 1 : 0);
        equal(0, BossTransitions.ignisBlastFrame(-1, 28) ? 1 : 0);
        System.out.println("CombatFX motion, colors, fade and six boss edges passed (" + assertions + " assertions)");
    }

    private static void near(double expected, double actual) {
        assertions++;
        if (!(Math.abs(expected - actual) < 1e-6)) throw new AssertionError(expected + " != " + actual);
    }

    private static void equal(int expected, int actual) {
        assertions++;
        if (expected != actual) throw new AssertionError(expected + " != " + actual);
    }
}
