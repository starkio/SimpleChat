package me.vetustus.server.simplechat.mixin;

//? (fabric || quilt) && ftbteams && >=1.20.5 && <1.20.6 {
/*import me.vetustus.server.simplechat.compat.Ftb1205Compatibility;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.ModifyVariable;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import java.util.ArrayList;
import java.util.List;

@Pseudo
@Mixin(targets = "dev.architectury.networking.simple.BaseS2CMessage", remap = false)
abstract class Ftb1205PacketMixin {
    // Architectury 12 encodes before checking whether the recipient can use the packet.
    @Inject(method = "sendTo(Lnet/minecraft/class_3222;)V", at = @At("HEAD"), cancellable = true)
    private void simplechat$checkRecipient(ServerPlayer player, CallbackInfo info) {
        ResourceLocation channel = Ftb1205Compatibility.ftbChannel(this);
        if (channel != null && player != null && !Ftb1205Compatibility.canReceive(player, channel)) {
            info.cancel();
        }
    }

    @ModifyVariable(method = "sendTo(Ljava/lang/Iterable;)V", at = @At("HEAD"), argsOnly = true)
    private Iterable<ServerPlayer> simplechat$checkRecipients(Iterable<ServerPlayer> players) {
        ResourceLocation channel = Ftb1205Compatibility.ftbChannel(this);
        if (channel == null) return players;
        List<ServerPlayer> recipients = new ArrayList<>();
        for (ServerPlayer player : players) {
            if (player == null || Ftb1205Compatibility.canReceive(player, channel)) recipients.add(player);
        }
        return recipients;
    }
}
*///?}
