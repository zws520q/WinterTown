package town.winter.combatfx;

import town.winter.combatfx.server.CombatCueState;

public final class CueStateTest {
    public static void main(String[] args) {
        var state = new CombatCueState();
        assert state.hit(50) == 1;
        assert state.hit(50) == 1;
        assert state.hit(105) == 2;
        assert state.hit(161) == 1;
        assert CombatCueState.pitch(1) == 1;
        assert CombatCueState.pitch(2) < CombatCueState.pitch(3);
        assert CombatCueState.pitch(3) == CombatCueState.pitch(4);
        assert CombatCueState.pitch(5) < CombatCueState.pitch(8);
        assert CombatCueState.pitch(8) == CombatCueState.pitch(999);
        assert Math.round(CombatCueState.pitch(8)*10000) == 10534;
        assert state.vital(.25) == 0;
        assert state.vital(.25) == 1;
        assert state.vital(.125) == 2;
        for (int i=0; i<9; i++) assert state.vital(.17) == 2;
        assert state.vital(.17) == 1;
        for (int i=0; i<9; i++) assert state.vital(.32) == 1;
        assert state.vital(.32) == 0;
        state.reset();
        assert state.hit(162) == 1;
        System.out.println("Combat cue assertions passed");
    }
}
