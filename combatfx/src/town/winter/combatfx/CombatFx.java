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
            boolean revival = version("hardcorerevival", "20.1.19") && version("balm", "7.3.44");
            boolean twilight = version("twilightforest", "4.3.2508");
            if (revival) RevivalHooks.install(twilight);
            LOG.info("CombatFX ready: protocol {}, revival {}, lifedrain {}",
                    CombatNetwork.VERSION, revival, revival && twilight);
        });
    }
}
