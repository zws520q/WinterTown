package town.winter.combatfx;

import com.mojang.logging.LogUtils;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.fml.ModList;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.event.lifecycle.FMLCommonSetupEvent;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import org.slf4j.Logger;
import town.winter.combatfx.compat.RevivalHooks;
import town.winter.combatfx.server.BossFeedback;

@Mod(CombatFx.ID)
public final class CombatFx {
    public static final String ID = "wintertown_combatfx";
    public static final Logger LOG = LogUtils.getLogger();

    public CombatFx() {
        MinecraftForge.EVENT_BUS.register(new BossFeedback());
        MinecraftForge.EVENT_BUS.register(new town.winter.combatfx.server.StoryEvents());
        MinecraftForge.EVENT_BUS.register(new town.winter.combatfx.server.CombatCues());
        MinecraftForge.EVENT_BUS.register(new town.winter.combatfx.dodge.DodgeServer());
        MinecraftForge.EVENT_BUS.register(new town.winter.combatfx.server.scaling.BossScaling());
        var loading = net.minecraftforge.fml.ModLoadingContext.get();
        loading.registerConfig(net.minecraftforge.fml.config.ModConfig.Type.SERVER,
                town.winter.combatfx.server.scaling.ScalingConfig.SPEC, "wintertown_combatfx-server.toml");
        if (net.minecraftforge.fml.loading.FMLEnvironment.dist.isClient()) {
            loading.registerConfig(net.minecraftforge.fml.config.ModConfig.Type.CLIENT,
                    town.winter.combatfx.client.ClientOptions.SPEC, "wintertown_combatfx-client.toml");
        }
        FMLJavaModLoadingContext.get().getModEventBus().addListener(this::setup);
    }

    public static boolean version(String mod, String exact) {
        return ModList.get().getModContainerById(mod)
                .map(container -> exact.equals(container.getModInfo().getVersion().toString()))
                .orElse(false);
    }

    private void setup(FMLCommonSetupEvent event) {
        event.enqueueWork(() -> {
            CombatNetwork.register();
            ShieldNetwork.register();
            CueNetwork.register();
            StoryNetwork.register();
            town.winter.combatfx.dodge.DodgeNetwork.register();
            boolean revival = version("hardcorerevival", "20.1.19") && version("balm", "7.3.44");
            boolean twilight = version("twilightforest", "4.3.2508");
            if (revival) RevivalHooks.install(twilight);
            LOG.info("CombatFX ready: protocol {}, revival {}, lifedrain {}",
                    CombatNetwork.VERSION, revival, revival && twilight);
            LOG.info("CombatFX boss scaling ready: {} writable production profiles",
                    town.winter.combatfx.server.scaling.BossScaling.writableProductionProfiles());
        });
    }
}
