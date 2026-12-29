package town.winter.combatfx.server.scaling;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

public final class BossScalingTest {
    private static int checks;

    public static void main(String[] args) {
        contributors();
        health();
        protection();
        exemptions();
        System.out.println("CombatFX phase 2: " + checks + " scaling, eligibility and protection assertions");
    }

    private static void contributors() {
        UUID first = new UUID(0, 1), second = new UUID(0, 2), third = new UUID(0, 3);
        var fight = new Participation(0);
        var active = at(47, Participation.Status.ACTIVE);
        var edge = at(48, Participation.Status.ACTIVE);
        var outside = at(48.1, Participation.Status.ACTIVE);
        var knocked = at(40, Participation.Status.KNOCKED_OUT);
        var remote = at(1, Participation.Status.INELIGIBLE);
        Map<UUID, Participation.Position> roster = new HashMap<>();
        roster.put(first, active);
        roster.put(second, edge);
        roster.put(third, remote);

        is(fight.active() == 0 && fight.peak() == 1);
        is(!fight.credit(third, remote, 0));
        is(!fight.credit(second, outside, 0));
        is(fight.credit(first, active, 1));
        is(fight.credit(first, active, 2));
        is(fight.active() == 1 && fight.peak() == 1);
        is(fight.projected(second, edge) == 2 && fight.peak() == 1);
        is(fight.credit(second, edge, 2));
        is(fight.active() == 2 && fight.peak() == 2);

        roster.put(second, at(64, Participation.Status.ACTIVE));
        fight.prune(roster::get, 3);
        is(fight.active() == 2 && fight.eligible(second, roster.get(second)));
        roster.put(second, at(64.1, Participation.Status.ACTIVE));
        fight.prune(roster::get, 4);
        is(fight.active() == 1 && fight.peak() == 2);
        is(!fight.credit(second, outside, 4));

        roster.put(second, edge);
        is(fight.credit(second, edge, 5));
        roster.put(first, knocked);
        fight.prune(roster::get, 6);
        is(fight.frozen(first) && fight.active() == 1 && fight.peak() == 2);
        is(!fight.canReset(999, true, false, false));
        roster.put(first, active);
        is(fight.restoreFromRescue(first, active, 12));
        is(!fight.frozen(first) && fight.active() == 2);
        fight.prune(roster::get, 211);
        is(fight.active() == 1);
        fight.prune(roster::get, 212);
        is(fight.active() == 0 && fight.peak() == 2);

        var replacement = new Participation(0);
        for (int n = 0; n < 8; n++) {
            UUID id = new UUID(1, n);
            is(replacement.credit(id, active, n));
        }
        is(replacement.active() == 8 && replacement.peak() == 6);
        replacement.prune(id -> null, 9);
        is(replacement.active() == 0 && replacement.peak() == 6);
        is(!replacement.canReset(607, false, false, false));
        is(!replacement.canReset(608, true, false, false));
        is(replacement.canReset(1207, true, false, false));

        var serial = new Participation(0);
        for (int i = 0; i < 8; i++) {
            serial.prune(id -> null, i);
            serial.credit(new UUID(2, i), active, i);
        }
        is(serial.peak() == 1);
        is(!serial.canReset(607, true, true, false));
        is(!serial.canReset(1206, true, false, false));
        is(serial.canReset(1207, true, false, false));
    }

    private static Participation.Position at(double distance, Participation.Status status) {
        return new Participation.Position(status, distance * distance);
    }

    private static void health() {
        double[] curve = {1, 1.65, 2.25, 2.8, 3.3, 3.7, 3.7, 3.7};
        for (int i = 0; i < curve.length; i++) close(curve[i], HealthScale.multiplier(i + 1));

        var boss = new FixtureHealth(200, 80, 1024);
        is(HealthScale.change(boss, 1) == null && boss.writes == 0);
        is(HealthScale.change(boss, 2) != null);
        close(330, boss.maximum());
        close(132, boss.health());
        var beforeThird = HealthScale.change(boss, 3);
        close(450, boss.maximum());
        close(180, boss.health());
        HealthScale.rollback(boss, beforeThird);
        close(330, boss.maximum());
        close(132, boss.health());
        HealthScale.change(boss, 3);
        boss.setHealth(boss.health() - 20);
        close(160, boss.health());
        HealthScale.change(boss, 6);
        close(740, boss.maximum());
        close(160.0 / 450, boss.health() / boss.maximum());
        int writes = boss.writes;
        is(HealthScale.change(boss, 8) == null && boss.writes == writes);
        is(HealthScale.tier(boss.modifier()) == 6);
        is(HealthScale.tier(Double.NaN) == 1);
        is(HealthScale.change(boss, 1) != null);
        close(200, boss.maximum());
        close(160.0 / 450, boss.health() / boss.maximum());
        is(boss.modifier() == 0);

        var clamped = new FixtureHealth(400, 160, 1024);
        is(HealthScale.change(clamped, 2) == null && clamped.writes == 0);
        var readback = new FixtureHealth(200, 80, 1024);
        readback.readBackLimit = 300;
        is(HealthScale.change(readback, 2) == null);
        close(200, readback.maximum());
        close(80, readback.health());
        var dead = new FixtureHealth(200, 0, 1024);
        is(HealthScale.change(dead, 2) == null && dead.writes == 0);
        var broken = new FixtureHealth(200, Float.NaN, 1024);
        is(HealthScale.change(broken, 2) == null && broken.writes == 0);
    }

    private static void protection() {
        var window = DamageRules.select(DamageRules.Mode.TRANSITION, true, true, 99, .12, .35);
        var rolling = DamageRules.select(DamageRules.Mode.ROLLING, true, false, 20, .12, .35);
        var pending = new DamageRules.Phase(.5, false, DamageRules.PhaseStatus.PENDING);
        var chosen = new DamageRules();
        var solo = chosen.decide(window, pending, 10, 1, true, 20, 54, 100);
        close(20, solo.damage());
        is(!solo.opens());
        var crossing = chosen.decide(window, pending, 10, 2, true, 20, 54, 100);
        close(4, crossing.damage());
        is(crossing.opens());
        chosen.acknowledgeWindow(window, pending, crossing, 10, 50, 100);
        close(0, chosen.decide(window, pending, 29, 2, true, 20, 50, 100).damage());
        close(20, chosen.decide(window, pending, 29, 2, false, 20, 50, 100).damage());
        var expired = chosen.decide(window, pending, 30, 2, true, 20, 50, 100);
        is(expired.expired() && !expired.opens());
        close(20, expired.damage());
        chosen.acknowledgeWindow(window, pending, expired, 30, 30, 100);
        is(!chosen.decide(window, pending, 31, 2, true, 20, 54, 100).opens());

        var strict = new DamageRules.Phase(.5, true, DamageRules.PhaseStatus.PENDING);
        var complete = new DamageRules.Phase(.5, true, DamageRules.PhaseStatus.COMPLETE);
        var strictRules = new DamageRules();
        var cut = strictRules.decide(window, strict, 1, 2, true, 20, 54, 100);
        is(54 - cut.damage() < 50);
        strictRules.acknowledgeWindow(window, strict, cut, 1, 54 - cut.damage(), 100);
        var finished = strictRules.decide(window, complete, 2, 2, true, 20, 50, 100);
        close(20, finished.damage());

        var budget = new DamageRules();
        budget.record(30, 50, 500); // Retain the unmodified first hit in the shared window.
        var next = budget.decide(rolling, null, 30, 2, true, 50, 350, 500);
        close(24, next.damage());
        budget.record(30, next.damage(), 500);
        close(17.5, budget.decide(rolling, null, 30, 2, true, 50, 326, 500).damage());
        close(.148, budget.recent(49));
        close(0, budget.recent(50));
        close(50, budget.decide(rolling, null, 50, 6, true, 50, 326, 500).damage());
        close(50, budget.decide(rolling, null, 49, 6, false, 50, 326, 500).damage());
        var restored = new DamageRules();
        restored.restoreWindow(true, 30, 31);
        is(restored.phaseUsed() && restored.protectionUntil() == Long.MIN_VALUE);
    }

    private static void exemptions() {
        is(BossProfiles.verifiedCount() == 2);
        is(BossProfiles.find("twilightforest:minoshroom").writesAllowed());
        is(BossProfiles.find("undergarden:forgotten_guardian").writesAllowed());
        is(BossProfiles.find("cataclysm:ignis") == null);
        is(BossProfiles.find("eternal_starlight:lunar_monstrosity") == null);
        for (String id : new String[] {"cataclysm:ignis", "cataclysm:ender_guardian",
                "eternal_starlight:starlight_golem", "goety:minister", "twilightforest:lich",
                "twilightforest:hydra", "aether:slider", "minecraft:ender_dragon", "unknown:boss"}) {
            is(BossProfiles.find(id) == null);
        }
        is(!BossProfiles.find("twilightforest:minoshroom").phase());
        is(!BossProfiles.find("undergarden:forgotten_guardian").phase());
        is(DamageRules.select(DamageRules.Mode.ROLLING, true, true, 20, .12, .35).mode() == DamageRules.Mode.OFF);
        is(DamageRules.select(DamageRules.Mode.TRANSITION, true, false, 20, .12, .35).mode() == DamageRules.Mode.OFF);
        is(DamageRules.select(DamageRules.Mode.ROLLING, false, false, 20, .12, .35).mode() == DamageRules.Mode.OFF);
    }

    private static void is(boolean condition) {
        checks++;
        if (!condition) throw new AssertionError("check " + checks);
    }

    private static void close(double expected, double actual) {
        checks++;
        if (!Double.isFinite(actual) || Math.abs(expected - actual) > .0001) {
            throw new AssertionError(expected + " != " + actual);
        }
    }

    private static final class FixtureHealth implements HealthScale.Health {
        float health;
        final double base;
        final double limit;
        double readBackLimit = Double.POSITIVE_INFINITY;
        double modifier;
        int writes;

        FixtureHealth(double base, float health, double limit) {
            this.base = base;
            this.health = health;
            this.limit = limit;
        }

        public float health() { return health; }
        public double maximum() { return Math.min(readBackLimit, sanitize(base * (1 + modifier))); }
        public double sanitize(double requested) { return Math.min(limit, requested); }
        public double modifier() { return modifier; }
        public void setModifier(double amount) { modifier = amount; writes++; }
        public void setHealth(float value) { health = value; writes++; }
    }
}
