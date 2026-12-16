package me.vetustus.server.simplechat.mixin;

//? neoforge && luckperms && ((>=1.21.10 && <=1.21.11) || (>=26.1 && <=26.1.2)) {
/*import net.minecraft.network.Connection;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.CommonListenerCookie;
import net.minecraft.server.network.ConfigurationTask;
import net.minecraft.server.network.ServerCommonPacketListenerImpl;
import net.minecraft.server.network.ServerConfigurationPacketListenerImpl;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(value = ServerConfigurationPacketListenerImpl.class, remap = false)
abstract class NeoLuckPermsLoginMixin extends ServerCommonPacketListenerImpl {
    protected NeoLuckPermsLoginMixin(MinecraftServer server, Connection connection, CommonListenerCookie cookie) {
        super(server, connection, cookie);
    }

    // LuckPerms #4272. Completing this task starts spawn preparation on the caller's thread.
    @Inject(method = "finishCurrentTask(Lnet/minecraft/server/network/ConfigurationTask$Type;)V",
            at = @At("HEAD"), cancellable = true)
    private void simplechat$finishLogin(ConfigurationTask.Type type, CallbackInfo ci) {
        if (!"luckperms:user_login".equals(type.id()) || server.isSameThread()) return;

        ci.cancel();
        ServerConfigurationPacketListenerImpl listener = (ServerConfigurationPacketListenerImpl) (Object) this;
        server.execute(() -> {
            // A disconnected player can lose this listener before the queued callback runs.
            if (server.isSameThread() && listener.isAcceptingMessages()
                    && listener.getConnection().getPacketListener() == listener) {
                listener.finishCurrentTask(type);
            }
        });
    }
}
*///?}
