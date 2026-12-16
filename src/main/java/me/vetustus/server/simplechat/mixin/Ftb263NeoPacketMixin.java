package me.vetustus.server.simplechat.mixin;

//? neoforge && ftbteams && >=26.3 && <26.5 {
/*import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.network.registration.NetworkRegistry;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Pseudo
@Mixin(targets = "dev.ftb.mods.ftblibrary.neoforge.platform.NeoNetworkingImpl", remap = false)
abstract class Ftb263NeoPacketMixin {
    @Inject(method = "sendToPlayer", at = @At("HEAD"), cancellable = true)
    private void simplechat$requireRecipientChannel(ServerPlayer player, CustomPacketPayload payload, CallbackInfo info) {
        Identifier id = payload.type().id();
        String namespace = id.getNamespace();
        if (("ftbteams".equals(namespace) || "ftblibrary".equals(namespace))
                && !NetworkRegistry.hasChannel(player.connection, id)) {
            info.cancel();
        }
    }
}
*///?}
