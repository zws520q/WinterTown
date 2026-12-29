package town.winter.combatfx.server;

import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.Mob;
import net.minecraftforge.common.util.FakePlayer;
import net.minecraftforge.event.entity.living.LivingDamageEvent;
import net.minecraftforge.event.entity.living.LivingEntityUseItemEvent;
import net.minecraftforge.event.entity.living.LivingEvent.LivingTickEvent;
import net.minecraftforge.event.entity.player.AttackEntityEvent;
import net.minecraftforge.event.entity.player.PlayerEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.registries.ForgeRegistries;
import town.winter.combatfx.StoryNetwork;

public final class StoryEvents {
    private static final String SAVE = "WinterTownCombatFxStory";
    private static final String PERSIST = "PlayerPersisted";

    private static CompoundTag seen(ServerPlayer player) {
        var forge = player.getPersistentData();
        if (!forge.m_128441_(PERSIST)) forge.m_128365_(PERSIST, new CompoundTag());
        var persisted = forge.m_128469_(PERSIST);
        if (!persisted.m_128441_(SAVE)) persisted.m_128365_(SAVE, new CompoundTag());
        return persisted.m_128469_(SAVE);
    }

    public static void first(ServerPlayer player, String trigger) {
        if (player instanceof FakePlayer || player.m_5833_()) return;
        String id = StoryNetwork.trigger(trigger);
        if (id == null || seen(player).m_128471_(id)) return;
        // Muted players can choose to see the cue on a future qualifying encounter.
        if (player.m_19880_().contains("wt_mute") || player.m_19880_().contains("wt_quiet")) return;
        if (StoryNetwork.send(player, id)) seen(player).m_128379_(id, true);
    }

    private static void dimension(ServerPlayer player) {
        first(player, player.m_9236_().m_46472_().m_135782_().toString());
    }

    @SubscribeEvent(priority = EventPriority.LOWEST)
    public void join(PlayerEvent.PlayerLoggedInEvent e) {
        if (e.getEntity() instanceof ServerPlayer player) dimension(player);
    }

    @SubscribeEvent
    public void enter(PlayerEvent.PlayerChangedDimensionEvent e) {
        if (e.getEntity() instanceof ServerPlayer player) dimension(player);
    }

    @SubscribeEvent
    public void clone(PlayerEvent.Clone e) {
        if (e.getOriginal() instanceof ServerPlayer original && e.getEntity() instanceof ServerPlayer player) {
            var copied = seen(original).m_6426_();
            seen(player);
            player.getPersistentData().m_128469_(PERSIST).m_128365_(SAVE, copied);
        }
    }

    private static void encounter(Entity target, ServerPlayer player) {
        while (target instanceof net.minecraftforge.entity.PartEntity<?> part) target = part.getParent();
        if (!(target instanceof Mob) || target.m_9236_() != player.m_9236_()
                || player.m_20280_(target) > 48 * 48) return;
        var key = ForgeRegistries.ENTITY_TYPES.getKey(target.m_6095_());
        if (key != null) first(player, key.toString());
    }

    @SubscribeEvent
    public void targeting(LivingTickEvent e) {
        if (e.getEntity() instanceof Mob mob && mob.m_5448_() instanceof ServerPlayer player
                && mob.f_19797_ % 10 == 0) encounter(mob, player);
    }

    @SubscribeEvent(priority = EventPriority.LOWEST)
    public void attack(AttackEntityEvent e) {
        if (e.getEntity() instanceof ServerPlayer player) encounter(e.getTarget(), player);
    }

    @SubscribeEvent(priority = EventPriority.LOWEST)
    public void damage(LivingDamageEvent e) {
        var attacker = e.getSource().m_7639_();
        if (e.getAmount() <= 0) return;
        if (attacker instanceof ServerPlayer player) encounter(e.getEntity(), player);
        if (attacker != null && e.getEntity() instanceof ServerPlayer player) encounter(attacker, player);
    }

    @SubscribeEvent(priority = EventPriority.LOWEST)
    public void meal(LivingEntityUseItemEvent.Finish e) {
        if (!(e.getEntity() instanceof ServerPlayer player)) return;
        var key = ForgeRegistries.ITEMS.getKey(e.getItem().m_41720_());
        if (key != null && (key.toString().equals("minecraft:mushroom_stew")
                || key.toString().equals("farmersdelight:vegetable_soup")
                || key.toString().equals("farmersdelight:beef_stew")))
            first(player, "wintertown:first_hearth_meal");
    }
}
