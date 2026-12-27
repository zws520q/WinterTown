package town.winter.orders;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.block.BedBlock;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.state.properties.BedPart;
import net.minecraft.world.phys.AABB;

/** Inspect only loaded blocks. Never ticket chunks or clear a player's floor, roof or furniture. */
final class TownSites {
    private static final Direction[] STEPS = {Direction.NORTH, Direction.SOUTH, Direction.EAST, Direction.WEST};

    static String address(BlockPos pos) {
        return pos.m_123341_() + ", " + pos.m_123342_() + ", " + pos.m_123343_();
    }

    static boolean bell(ServerLevel w, BlockPos p) {
        return p != null && w.m_46805_(p) && w.m_8055_(p).m_60713_(Blocks.f_50680_);
    }

    /** Both halves of the same bed must resolve to a single room key. */
    static BlockPos bed(ServerLevel w, BlockPos pos) {
        if (pos == null || !w.m_46805_(pos)) return null;
        var state = w.m_8055_(pos);
        if (!(state.m_60734_() instanceof BedBlock)) return null;
        var facing = state.m_61143_(HorizontalDirectionalBlock.f_54117_);
        var head = state.m_61143_(BedBlock.f_49440_) == BedPart.HEAD ? pos : pos.m_121945_(facing);
        var foot = head.m_121945_(facing.m_122424_());
        if (!w.m_46805_(head) || !w.m_46805_(foot)) return null;
        for (BlockPos part : List.of(head, foot)) {
            var block = w.m_8055_(part);
            if (block.m_60734_() != state.m_60734_() || block.m_61143_(BedBlock.f_49441_)
                    || block.m_61143_(HorizontalDirectionalBlock.f_54117_) != facing
                    || block.m_61143_(BedBlock.f_49440_) != (part.equals(head) ? BedPart.HEAD : BedPart.FOOT)) {
                return null;
            }
        }
        return head.m_7949_();
    }

    private static boolean floor(ServerLevel w, BlockPos p) {
        if (!w.m_46805_(p) || w.m_151570_(p.m_7494_()) || !w.m_6857_().m_61937_(p)
                || !w.m_8055_(p).m_60795_() || !w.m_8055_(p.m_7494_()).m_60795_()) return false;
        var below = p.m_7495_();
        var state = w.m_8055_(below);
        return state.m_60783_(w, below, Direction.UP) && !state.m_60713_(Blocks.f_50450_)
                && !state.m_60713_(Blocks.f_50128_) && !state.m_60713_(Blocks.f_152499_);
    }

    private static boolean clear(ServerLevel w, BlockPos p) {
        return floor(w, p) && w.m_45976_(LivingEntity.class, new AABB(p, p.m_7918_(1, 2, 1))
                .m_82406_(0.10)).isEmpty();
    }

    /** Walkable cells connected to a point next to the bell. A hanging bell may be two blocks up. */
    static List<BlockPos> platform(ServerLevel w, BlockPos bell) {
        Set<BlockPos> seen = new HashSet<>();
        List<BlockPos> spots = new ArrayList<>();
        for (int dy : new int[]{0, -1, -2}) {
            for (var d : STEPS) {
                BlockPos start = bell.m_121945_(d).m_6630_(dy);
                if (!floor(w, start) || !seen.add(start)) continue;
                List<BlockPos> queue = new ArrayList<>();
                queue.add(start);
                for (int i = 0; i < queue.size(); i++) {
                    var next = queue.get(i);
                    if (clear(w, next)) spots.add(next);
                    if (next.m_123331_(bell) >= 16) continue;
                    for (var dir : STEPS) {
                        var p = next.m_121945_(dir);
                        if (seen.add(p) && floor(w, p)) queue.add(p);
                    }
                }
            }
            if (!spots.isEmpty()) break;
        }
        spots.sort(java.util.Comparator.comparingDouble(bell::m_123331_));
        return spots;
    }

    /** Short connected walks only. A small furnished room may have just one usable position. */
    static List<BlockPos> room(ServerLevel w, BlockPos bed) {
        if (bed == null || !bed.equals(bed(w, bed))) return List.of();
        var facing = w.m_8055_(bed).m_61143_(HorizontalDirectionalBlock.f_54117_);
        for (BlockPos part : List.of(bed, bed.m_121945_(facing.m_122424_()))) {
            for (var dir : STEPS) {
                var first = part.m_121945_(dir);
                if (!clear(w, first)) continue;
                List<BlockPos> route = new ArrayList<>();
                route.add(first);
                for (int i = 0; i < route.size(); i++) {
                    for (var step : STEPS) {
                        var next = route.get(i).m_121945_(step);
                        if (route.contains(next) || !clear(w, next)) continue;
                        route.add(next);
                        if (route.size() == 3) return route;
                    }
                }
                return route;
            }
        }
        return List.of();
    }

    private TownSites() {}
}
