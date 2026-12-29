package town.winter.combatfx.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import java.util.Comparator;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.LevelRenderer;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.client.event.RenderLevelStageEvent;

final class CueWorldRenderer {
    record Afterimage(Vec3 origin, int yaw, int pose, long at) {}
    record ShieldSpark(Vec3 origin, double yaw, long at, boolean remote) {}

    private CueWorldRenderer() {}

    static void render(RenderLevelStageEvent event, long time, List<Afterimage> shadows, List<ShieldSpark> sparks) {
        Vec3 eye = event.getCamera().m_90583_();
        var buffer = Minecraft.m_91087_().m_91269_().m_110104_();
        var material = RenderType.m_269313_();
        var vertices = buffer.m_6299_(material);
        var stack = event.getPoseStack();
        shadows.stream().sorted(Comparator.comparingDouble((Afterimage image) -> eye.m_82557_(image.origin())).reversed())
                .forEach(image -> shadow(stack, vertices, eye, image, time));
        for (var spark : sparks) {
            spark(stack, vertices, eye, spark, time);
        }
        buffer.m_109912_(material);
    }

    private static void shadow(PoseStack stack, VertexConsumer vertices, Vec3 eye, Afterimage image, long time) {
        Vec3 pos = image.origin();
        if (eye.m_82557_(pos.m_82520_(0, .95, 0)) < .65*.65) return;
        float left = Math.max(0, 1 - (time-image.at())/450f);
        float alpha = .26f*left*left;
        stack.m_85836_();
        stack.m_85837_(pos.f_82479_-eye.f_82479_, pos.f_82480_-eye.f_82480_-.18*image.pose(), pos.f_82481_-eye.f_82481_);
        stack.m_252781_(Axis.f_252436_.m_252977_(-image.yaw()*360/256f));
        segment(stack, vertices, 0, 1.52, .125, .25, .25, 12, alpha);
        segment(stack, vertices, 0, 1.34, .25, .56, .14, 12, alpha);
        segment(stack, vertices, -.32, 1.32, .065, .55, .065, -14, alpha);
        segment(stack, vertices, .32, 1.32, .065, .55, .065, 14, alpha);
        segment(stack, vertices, -.13, .78, .11, .75, .11, 18, alpha);
        segment(stack, vertices, .13, .78, .11, .75, .11, -18, alpha);
        stack.m_85849_();
    }

    private static void segment(PoseStack stack, VertexConsumer vertices, double x, double y,
                                double width, double height, double depth, float degrees, float alpha) {
        stack.m_85836_();
        stack.m_85837_(x, y, 0);
        stack.m_252781_(Axis.f_252529_.m_252977_(degrees));
        LevelRenderer.m_269208_(stack, vertices, -width, -height, -depth, width, 0, depth, .76f, .86f, .85f, alpha);
        stack.m_85849_();
    }

    private static void spark(PoseStack stack, VertexConsumer vertices, Vec3 eye, ShieldSpark spark, long time) {
        double progress = (time-spark.at())/140.;
        double dx = -Math.sin(spark.yaw()), dz = Math.cos(spark.yaw());
        Vec3 pos = spark.origin().m_82520_(dx*.46+dz*.22, 1.15, dz*.46-dx*.22);
        if (eye.m_82557_(pos) < .55*.55) return;
        float alpha = (float)((1-progress)*(1-progress)*.85);
        int count = spark.remote() ? 2 : 3;
        for (int i=0; i<count; i++) {
            double turn = spark.yaw() + Math.toRadians((i-1)*14);
            double x = pos.f_82479_ - eye.f_82479_ - Math.sin(turn)*progress*.23;
            double z = pos.f_82481_ - eye.f_82481_ + Math.cos(turn)*progress*.23;
            double y = pos.f_82480_ - eye.f_82480_ + (i-1)*progress*.05;
            stack.m_85836_();
            stack.m_85837_(x, y, z);
            stack.m_252781_(Axis.f_252436_.m_252977_((float)-Math.toDegrees(turn)));
            LevelRenderer.m_269208_(stack, vertices, -.006, -.006, 0, .006, .006, .09, 1f, .77f, .39f, alpha);
            stack.m_85849_();
        }
    }
}
