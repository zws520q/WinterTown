package town.winter.combatfx.client;

import java.util.ArrayList;
import java.util.List;

final class HudLayout {
    record Box(int x, int y, int width, int height) {
        int center() { return x + width / 2; }
        int right() { return x + width; }
        int bottom() { return y + height; }
        Box padded(int p) { return new Box(x - p, y - p, width + 2*p, height + 2*p); }
        boolean intersects(Box other) {
            return x < other.right() && right() > other.x && y < other.bottom() && bottom() > other.y;
        }
    }

    final int width, height, center, top;
    private final List<Box> occupied = new ArrayList<>();

    HudLayout(int width, int height, int top) {
        this.width = width;
        this.height = height;
        this.center = (width + 1) / 2;
        this.top = top;
    }

    void reserve(Box box, int padding) {
        if (box.width() > 0 && box.height() > 0) occupied.add(box.padded(padding));
    }

    boolean available(Box box) {
        return box.width() > 0 && box.height() > 0 && box.x() >= 4 && box.right() <= width - 4
                && box.y() >= top && box.bottom() <= height - 4 && occupied.stream().noneMatch(box::intersects);
    }

    Box claim(Box box, int padding) {
        if (!available(box)) return null;
        reserve(box, padding);
        return box;
    }

    Box centered(int y, int w, int h) { return new Box(center - w/2, y, w, h); }

    Box near(int y, int w, int h) {
        for (int step = 0; step <= height; step += 4) {
            var box = claim(centered(y-step,w,h),2);
            if (box != null) return box;
            if (step > 0) {
                box = claim(centered(y+step,w,h),2);
                if (box != null) return box;
            }
        }
        return null;
    }

    Box nearScaled(int centerY, int w, int h) {
        for (int percent = 100; percent >= 85; percent--) {
            int fittedWidth = Math.round(w * percent / 100f);
            int fittedHeight = Math.round(h * percent / 100f);
            var box = near(centerY - fittedHeight / 2, fittedWidth, fittedHeight);
            if (box != null) return box;
        }
        return null;
    }

    Box above(int y, int w, int h) {
        for (int row = y; row >= top; row -= 4) {
            var placed = claim(centered(row, w, h), 2);
            if (placed != null) return placed;
        }
        return null;
    }
}
