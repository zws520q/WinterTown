package town.winter.combatfx;

public final class FxMath {
    private FxMath() {}

    public static double clamp(double value) {
        return Math.max(0, Math.min(1, value));
    }

    public static double amplitude(double progress) {
        return curve(progress, .5, 1, 2);
    }

    public static double frequency(double progress) {
        return curve(progress, 1, 2, 3.5);
    }

    private static double curve(double p, double first, double middle, double last) {
        if (p <= .4) return first;
        if (p <= .75) return first + (middle - first) * ((p - .4) / .35);
        return middle + (last - middle) * ((clamp(p) - .75) / .25);
    }

    public static int rescueColor(double p) {
        if (p <= .4) return 0xa9e6b5;
        if (p <= .75) return interpolate(0xa9e6b5, 0xc7e5b5, (p - .4) / .35);
        return interpolate(0xc7e5b5, 0xebd99c, (clamp(p) - .75) / .25);
    }

    private static int interpolate(int a, int b, double p) {
        int color = 0;
        for (int bit = 0; bit <= 16; bit += 8) {
            int first = a >> bit & 255;
            int last = b >> bit & 255;
            color |= (int) Math.round(first + p * (last - first)) << bit;
        }
        return color;
    }

    public static double fade(long time, int fadeIn, int hold, int fadeOut) {
        if (time <= 0) return 0;
        if (time < fadeIn) return (double) time / fadeIn;
        return 1 - clamp((double) (time - fadeIn - hold) / fadeOut);
    }

    public static double wave(long elapsed, int duration, double hz, double phase) {
        if (elapsed < 0 || elapsed >= duration) return 0;
        double remaining = 1 - (double) elapsed / duration;
        return remaining * remaining * Math.sin(2 * Math.PI * hz * elapsed / 1000 + phase);
    }

    public static double rebound(long elapsed) {
        if (elapsed < 0 || elapsed >= 220) return 0;
        double remaining = 1 - elapsed / 220.0;
        return remaining * remaining * Math.cos(2 * Math.PI * elapsed / 220);
    }
}
