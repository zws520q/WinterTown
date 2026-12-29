package town.winter.combatfx;

import town.winter.combatfx.dodge.DodgeState;

public final class DodgeStateTest {
    public static void main(String[] args) {
        var state = new DodgeState(0, 3, 24);
        assert state.start() && state.charges() == 2 && state.guarded();
        state.advance(5);
        assert state.acting() && state.progress() == 0 && !state.start();
        state.advance(6);
        assert !state.acting() && state.guarded() && state.progress() == 0;
        state.advance(7);
        assert !state.guarded() && !state.start() && state.progress() == 1;
        state.advance(8);
        assert state.start() && state.charges() == 1 && state.progress() == 2;
        state.advance(16);
        assert state.start() && state.charges() == 0 && state.progress() == 4;
        state.advance(22);
        assert state.guarded() && state.progress() == 4;
        state.releaseTail();
        assert !state.guarded();
        state.advance(41);
        assert state.charges() == 0 && state.progress() == 23 && !state.start();
        state.advance(42);
        assert state.charges() == 1 && state.progress() == 0;
        state.advance(66);
        assert state.charges() == 2;
        state.advance(90);
        assert state.charges() == 3 && state.progress() == 0;
        state.attributes(7, 12);
        assert state.charges() == 3 && state.limit() == 7;
        state.advance(96);
        state.attributes(3, 24);
        assert state.charges() == 3 && state.progress() == 0;
        var resume = new DodgeState(0, 3, 24, 1, 15, 2);
        assert !resume.start() && resume.charges() == 1 && resume.progress() == 15;
        resume.advance(2);
        assert resume.start() && resume.charges() == 0 && resume.progress() == 17;
        assert !DodgeState.inputExpired(4, 8) && DodgeState.inputExpired(3, 8);
        assert !DodgeState.inputExpired(38, 42) && DodgeState.inputExpired(37, 42);
        var link = new DodgeState(0, 3, 24);
        assert link.start();
        for (int tick = 0; tick <= 8; tick++) {
            link.advance(tick);
            assert link.followUpOpen() == (tick == 4 || tick == 5);
            assert link.acting() == (tick < 6);
        }
        System.out.println("Dodge ledger assertions passed");
    }
}
