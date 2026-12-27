package town.winter.orders;

import com.simibubi.create.content.kinetics.base.KineticBlockEntity;
import com.withouthonor.npcs.common.entity.CompanionEntity;
import com.withouthonor.npcs.common.storage.CompanionIndex;
import dev.ftb.mods.ftbquests.quest.ServerQuestFile;
import dev.ftb.mods.ftbteams.data.TeamManagerImpl;
import java.util.HashMap;
import java.util.Map;
import java.util.WeakHashMap;
import net.minecraft.commands.Commands;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.BedBlock;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.CropBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraftforge.common.Tags;
import net.minecraftforge.event.RegisterCommandsEvent;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.EntityJoinLevelEvent;
import net.minecraftforge.event.entity.player.PlayerEvent;
import net.minecraftforge.event.entity.player.PlayerInteractEvent;
import net.minecraftforge.event.level.BlockEvent;
import net.minecraftforge.event.server.ServerStartedEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

@Mod.EventBusSubscriber(modid = "wintertown_orders")
public final class TownEvents {
    private TownEvents() {}

    @SubscribeEvent
    public static void started(ServerStartedEvent event) {
        TownNpc.upgradeHomes(event.getServer().m_129783_());
    }

    @SubscribeEvent
    public static void commands(RegisterCommandsEvent e) {
        e.getDispatcher().register(Commands.m_82127_("wttown").executes(ctx -> {
            TownMenu.board(ctx.getSource().m_81375_(), null);
            return 1;
        }));
    }

    @SubscribeEvent
    public static void firstVisit(PlayerEvent.PlayerLoggedInEvent e) {
        if (e.getEntity() instanceof ServerPlayer p) {
            var level = p.f_8924_.m_129783_();
            var t = TownData.get(level);
            TownVisits.say(p, t.bell == null
                    ? "建好镇子后，主手拿纸，潜行右键一口钟来接待旅客。 /wttown 打开来客簿。"
                    : "接待钟在 " + TownSites.address(t.bell) + "。 /wttown 查看今日来客和已入住的居民。");
        }
    }

    @SubscribeEvent
    public static void leave(PlayerEvent.PlayerLoggedOutEvent e) {
        if (e.getEntity() instanceof ServerPlayer p) {
            TownData.get(p.f_8924_.m_129783_()).picks.remove(p.m_20148_());
        }
    }

    private static void unlock(ServerLevel w, String gate) {
        var t = TownData.get(w);
        if (!t.unlocked.add(gate)) return;
        t.m_77762_();
        for (var id : Guests.BOOK.specials()) {
            var person = Guests.person(id);
            if (gate.equals(person.gate())) {
                TownVisits.news(w, person.name() + " 寄来了《" + person.story()
                        + "》。主手拿纸，潜行右键接待钟即可回信约访。");
            }
        }
    }

    static void teamLetter(ServerPlayer p) {
        var w = p.f_8924_.m_129783_();
        if (TownData.get(w).unlocked.contains("orders") || ServerQuestFile.INSTANCE == null
                || TeamManagerImpl.INSTANCE == null) return;
        var team = TeamManagerImpl.INSTANCE.getTeamForPlayer(p).orElse(null);
        if (team == null) return;
        var progress = ServerQuestFile.INSTANCE.getNullableTeamData(team.getTeamId());
        // A letter must never depend on the addressee's own (still inaccessible) order.
        if (progress != null && OrderBook.INITIAL_TASKS.stream()
                .allMatch(id -> progress.getProgress(id.longValue()) >= OrderBook.BY_TASK.get(id).quantity())) {
            unlock(w, "orders");
        }
    }

    private static boolean paper(PlayerInteractEvent event) {
        return event.getHand() == InteractionHand.MAIN_HAND && event.getEntity().m_6144_()
                && event.getItemStack().m_150930_(Items.f_42516_) && !event.getEntity().m_5833_();
    }

    private static void handled(PlayerInteractEvent event) {
        event.setCancellationResult(InteractionResult.SUCCESS);
        event.setCanceled(true);
    }

    @SubscribeEvent
    public static void block(PlayerInteractEvent.RightClickBlock e) {
        boolean crystal = e.getHand() == InteractionHand.MAIN_HAND && e.getEntity().m_6144_()
                && e.getItemStack().m_150930_(Items.f_151049_) && !e.getEntity().m_5833_();
        if (!crystal && !paper(e)) return;
        var pos = e.getPos();
        var w = e.getLevel();
        var state = w.m_8055_(pos);
        boolean bell = state.m_60713_(Blocks.f_50680_);
        if (crystal) {
            if (!bell) return;
            handled(e);
            if (!(e.getEntity() instanceof ServerPlayer p)) return;
            var level = p.f_8924_.m_129783_();
            var town = TownData.get(level);
            if (level != w || !pos.equals(town.bell) || !TownVisits.close(p, pos)) {
                TownVisits.say(p, "请先拿纸潜行右键钟，登记接待钟。紫水晶只在接待钟旁有回应。");
            } else if (town.unlocked.contains("amethyst")) {
                TownVisits.say(p, town.homes.containsKey(Vivian.ID) ? "薇薇安已经入住了。去住处找她吧。"
                        : "薇薇安的来信还在。换成纸，潜行右键接待钟即可约访。");
            } else {
                unlock(level, "amethyst");
            }
            return;
        }
        boolean bed = state.m_60734_() instanceof BedBlock;
        boolean machine = !bell && !bed && w.m_7702_(pos) instanceof KineticBlockEntity;
        if (!bell && !bed && !machine) return;
        handled(e);
        if (!(e.getEntity() instanceof ServerPlayer p)) return;
        if (p.f_8924_.m_129783_() != w) {
            TownVisits.say(p, "请回主世界登记。");
            return;
        }
        if (bell) TownMenu.board(p, pos);
        if (bed) TownVisits.chooseBed(p, pos);
        if (machine && w.m_7702_(pos) instanceof KineticBlockEntity device) {
            if (Math.abs(device.getSpeed()) > 0) {
                unlock(p.f_8924_.m_129783_(), "power");
                TownVisits.say(p, "已记录动力。可在接待钟旁约顾衡来访。");
            } else {
                TownVisits.say(p, "这台机械还没转起来。通上动力后再来看看。");
            }
        }
    }

    private static void talk(PlayerInteractEvent e, Entity target) {
        // Tags are server-only. On clients leave the packet's usual handling intact.
        if (!(target instanceof CompanionEntity) || !(e.getEntity() instanceof ServerPlayer p)
                || e.getHand() != InteractionHand.MAIN_HAND || !p.m_6144_() || p.m_5833_()) return;
        var tags = target.m_19880_();
        boolean guest = tags.contains(TownNpc.TEMP);
        if (guest && paper(e)) {
            handled(e);
            if (e instanceof PlayerInteractEvent.EntityInteract) TownMenu.face(p, target.m_20148_());
            return;
        }
        if (!tags.contains(guest ? "wt_guest_vivian" : "wt_resident_vivian")) return;
        // One physical click sends both INTERACT_AT and INTERACT for WH companions.
        // Consume both, but transact only on the generic main-hand interaction.
        handled(e);
        if (!(e instanceof PlayerInteractEvent.EntityInteract)) return;
        var w = p.f_8924_.m_129783_();
        if (p.m_9236_() != w || target.m_9236_() != w || !target.m_6084_() || !p.m_6084_()
                || p.m_20280_(target) > 25 || !p.m_142582_(target)
                || !p.f_8924_.m_6846_().m_11314_().contains(p)) return;
        if (guest || !TownData.get(w).homes.containsKey(Vivian.ID)) {
            TownVisits.say(p, "等薇薇安入住后再来送礼吧。请先用纸选空床，再当面邀请。");
            return;
        }
        Vivian.visit(p);
    }

    @SubscribeEvent(priority = EventPriority.HIGH)
    public static void face(PlayerInteractEvent.EntityInteractSpecific e) {
        talk(e, e.getTarget());
    }

    @SubscribeEvent(priority = EventPriority.HIGH)
    public static void face(PlayerInteractEvent.EntityInteract e) {
        talk(e, e.getTarget());
    }

    // Right-click harvest mods may replant a crop. Confirm an actual change at tick end.
    private static final Map<ServerLevel, Map<BlockPos, BlockState>> PENDING = new WeakHashMap<>();

    private static void harvest(ServerLevel w, BlockPos pos, BlockState state) {
        if (!(state.m_60734_() instanceof CropBlock crop) || !crop.m_52307_(state)
                || w != w.m_7654_().m_129783_() || TownData.get(w).unlocked.contains("harvest")) return;
        int top = w.m_6924_(Heightmap.Types.WORLD_SURFACE, pos.m_123341_(), pos.m_123343_());
        for (BlockPos above = pos.m_7494_(); above.m_123342_() < top; above = above.m_7494_()) {
            if (w.m_8055_(above).m_204336_(Tags.Blocks.GLASS)) {
                PENDING.computeIfAbsent(w, k -> new HashMap<>()).put(pos.m_7949_(), state);
                break;
            }
        }
    }

    @SubscribeEvent(priority = EventPriority.LOWEST)
    public static void harvest(BlockEvent.BreakEvent e) {
        if (e.getLevel() instanceof ServerLevel w && !e.getPlayer().m_5833_()) {
            harvest(w, e.getPos(), e.getState());
        }
    }

    @SubscribeEvent(priority = EventPriority.HIGHEST)
    public static void harvest(PlayerInteractEvent.RightClickBlock e) {
        if (e.getLevel() instanceof ServerLevel w && !e.getEntity().m_5833_()) {
            harvest(w, e.getPos(), w.m_8055_(e.getPos()));
        }
    }

    @SubscribeEvent
    public static void tick(TickEvent.ServerTickEvent e) {
        if (e.phase != TickEvent.Phase.END) return;
        var level = e.getServer().m_129783_();
        var changes = PENDING.remove(level);
        if (changes != null) {
            for (var entry : changes.entrySet()) {
                if (!level.m_46805_(entry.getKey())) continue;
                var state = level.m_8055_(entry.getKey());
                if (state.m_60795_() || (state.m_60734_() instanceof CropBlock crop
                        && crop == entry.getValue().m_60734_() && !crop.m_52307_(state))) {
                    unlock(level, "harvest");
                    break;
                }
            }
        }
        if (e.getServer().m_129921_() % 40 == 0) TownVisits.refresh(level, TownData.get(level));
    }

    /** Reject yesterday's visitors even if the station was unloaded when the train left. */
    @SubscribeEvent
    public static void joining(EntityJoinLevelEvent e) {
        if (!(e.getLevel() instanceof ServerLevel w) || !e.loadedFromDisk()
                || !(e.getEntity() instanceof CompanionEntity npc)
                || !npc.m_19880_().contains(TownNpc.TEMP)) return;
        var t = TownData.get(w);
        var id = t.visitorId(npc.m_20148_());
        if (id == null || t.day != DailyRoll.day(w.m_46468_()) || t.homes.containsKey(id)) {
            e.setCanceled(true);
            CompanionIndex.get(w.m_7654_()).remove(npc.m_20148_());
        }
    }
}
