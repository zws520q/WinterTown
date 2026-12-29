package town.winter.combatfx.mixin;

import net.combatroll.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.resources.ResourceLocation;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;
import town.winter.combatfx.dodge.DodgeServer;

@Mixin(targets = "net.combatroll.network.ServerNetwork", remap = false)
abstract class DodgePublishMixin {
    @Redirect(method = "initializeHandlers", at = @At(value = "INVOKE",
            target = "Lnet/combatroll/fabricmc/fabric/api/networking/v1/ServerPlayNetworking;registerGlobalReceiver(Lnet/minecraft/resources/ResourceLocation;Lnet/combatroll/fabricmc/fabric/api/networking/v1/ServerPlayNetworking$PlayChannelHandler;)Z"),
            require = 1, allow = 1)
    private static boolean combatfx$rollPublish(ResourceLocation id, ServerPlayNetworking.PlayChannelHandler original) {
        if (!id.equals(net.combatroll.network.Packets.RollPublish.ID))
            return ServerPlayNetworking.registerGlobalReceiver(id, original);
        DodgeServer.publishHook = true;
        return ServerPlayNetworking.registerGlobalReceiver(id, (server, player, connection, data, sender) -> {
            if (!DodgeServer.active()) original.receive(server, player, connection, data, sender);
        });
    }
}
