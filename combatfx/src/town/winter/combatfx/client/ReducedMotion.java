package town.winter.combatfx.client;

import com.sun.jna.Function;
import com.sun.jna.NativeLibrary;
import com.sun.jna.Platform;
import com.sun.jna.ptr.IntByReference;

final class ReducedMotion {
    private ReducedMotion() {}

    static boolean requested() {
        if (Boolean.getBoolean("wintertown.reduceMotion")) return true;
        if (!Platform.isWindows()) return false;
        try {
            var enabled = new IntByReference();
            var query = NativeLibrary.getInstance("user32")
                    .getFunction("SystemParametersInfoW", Function.ALT_CONVENTION);
            int ok = query.invokeInt(new Object[] {0x1042, 0, enabled.getPointer(), 0});
            return ok != 0 && enabled.getValue() == 0;
        } catch (RuntimeException | LinkageError unavailable) {
            return false;
        }
    }
}
