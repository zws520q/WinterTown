package town.winter.combatfx.server;

import java.lang.reflect.Method;
import java.util.Optional;
import net.minecraft.world.entity.Mob;
import town.winter.combatfx.CombatFx;

/** The sealed Cataclysm 3.31 shield-explosion branch runs at animation tick 25. */
final class IgnisAnimation {
    private record Reader(Object shieldBreak, Method animation, Method tick) {}

    private static final ClassValue<Optional<Reader>> READERS = new ClassValue<>() {
        @Override
        protected Optional<Reader> computeValue(Class<?> type) {
            if (!CombatFx.version("cataclysm", "3.31")) return Optional.empty();
            try {
                return Optional.of(new Reader(type.getField("BREAK_THE_SHIELD").get(null),
                        type.getMethod("getAnimation"), type.getMethod("getAnimationTick")));
            } catch (ReflectiveOperationException | LinkageError | RuntimeException unavailable) {
                CombatFx.LOG.warn("CombatFX Ignis animation unavailable; observing the shield loss flag");
                return Optional.empty();
            }
        }
    };

    private IgnisAnimation() {}

    static int frame(Mob mob) {
        var reader = READERS.get(mob.getClass()).orElse(null);
        if (reader == null) return -1;
        try {
            return reader.animation().invoke(mob) == reader.shieldBreak()
                    ? (int) reader.tick().invoke(mob) : -1;
        } catch (ReflectiveOperationException | RuntimeException unavailable) {
            return -1;
        }
    }
}
