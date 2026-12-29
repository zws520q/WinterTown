package town.winter.combatfx.server.scaling;

final class HealthScale {
    private static final double[] CURVE = {1.00, 1.65, 2.25, 2.80, 3.30, 3.70};

    interface Health {
        float health();
        double maximum();
        double sanitize(double target);
        double modifier();
        void setModifier(double amount);
        void setHealth(float health);
    }

    record Snapshot(double modifier, double maximum, float health) {}

    private HealthScale() {}

    static double multiplier(int people) { return CURVE[Math.max(1, Math.min(6, people)) - 1]; }

    static int tier(double modifier) {
        for (int tier = 2; tier <= CURVE.length; tier++) {
            if (close(modifier, multiplier(tier) - 1)) return tier;
        }
        return 1;
    }

    static boolean valid(double value) { return Double.isFinite(value) && value > 0; }

    static boolean close(double measured, double expected) {
        return Double.isFinite(measured) && Double.isFinite(expected) && Math.abs(measured - expected) <= .00001 * Math.max(1, Math.abs(expected));
    }

    static Snapshot change(Health target, int people) {
        double current = target.maximum();
        float remaining = target.health();
        double oldModifier = target.modifier();
        double factor = multiplier(people);
        double nativeMax = current / (1 + oldModifier);
        if (!valid(nativeMax) || !valid(remaining) || remaining > current + .001 || !Double.isFinite(oldModifier)
                || oldModifier < 0 || close(oldModifier, factor - 1)) return null;
        double requested = nativeMax * factor;
        double largest = nativeMax * multiplier(6);
        if (!close(target.sanitize(requested), requested)
                || (people > 1 && !close(target.sanitize(largest), largest))) return null;

        var snapshot = new Snapshot(oldModifier, current, remaining);
        target.setModifier(factor - 1);
        double measured = target.maximum();
        if (!close(measured, requested)) {
            rollback(target, snapshot);
            return null;
        }
        target.setHealth((float) (measured * remaining / current));
        return snapshot;
    }

    static void rollback(Health target, Snapshot snapshot) {
        target.setModifier(snapshot.modifier());
        if (valid(target.health()) && close(target.maximum(), snapshot.maximum())) target.setHealth(snapshot.health());
    }
}
