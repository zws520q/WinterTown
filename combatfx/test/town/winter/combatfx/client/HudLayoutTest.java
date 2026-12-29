package town.winter.combatfx.client;

public final class HudLayoutTest {
    public static void main(String[] args) {
        for (int width : new int[] {320,480,640,960}) {
            for (int height : new int[] {240,270,360,540}) {
                for (int bossBottom : new int[] {26,50,94}) {
                    var layout = new HudLayout(width,height,bossBottom+4);
                    var crosshair = layout.centered(height/2-5,10,10);
                    layout.reserve(crosshair,2);
                    var rack = layout.centered(height-50,182,50);
                    layout.reserve(rack,4);
                    var rescue = layout.near((int)(height*.58)-11,124,22);
                    var victory = layout.near((int)(height*.32)-12,150,20);
                    var shield = layout.above((int)(height*.40)-10,160,20);
                    var subtitle = layout.above(height-101,Math.min(192,width-16),20);
                    var shown = java.util.stream.Stream.of(rescue,victory,shield,subtitle)
                            .filter(java.util.Objects::nonNull).toList();
                    assert rescue != null;
                    for (var box : shown) {
                        assert box.y() >= bossBottom+4;
                        assert !box.intersects(crosshair.padded(2));
                        assert !box.intersects(rack.padded(4));
                    }
                    for (int i=0;i<shown.size();i++)
                        for (int j=i+1;j<shown.size();j++)
                            assert !shown.get(i).intersects(shown.get(j).padded(2));
                }
            }
        }
        assert new HudLayout(320,240,4).above(20,318,20) == null;
        System.out.println("CombatFX HUD priority and geometry passed (48 layouts)");
    }
}
