package me.vetustus.server.simplechat.mixin;

//? forge && >=1.21.9 && <1.21.10 {
/*import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraftforge.fml.config.ConfigTracker;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

// Forge 59.0.5 calls forceUnload from showGui instead of onServerExit.
// In nogui mode the common config watcher otherwise keeps the JVM alive after /stop.
@Mixin(value = DedicatedServer.class, remap = false)
abstract class ForgeConfigShutdownMixin {
    @Inject(method = "onServerExit", at = @At("TAIL"))
    private void simplechat$finishConfigWatcher(CallbackInfo ci) {
        if (!((DedicatedServer) (Object) this).hasGui()) {
            ConfigTracker.INSTANCE.forceUnload();
        }
    }
}
*///?}
