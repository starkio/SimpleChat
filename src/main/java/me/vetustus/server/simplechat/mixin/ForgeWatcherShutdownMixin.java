package me.vetustus.server.simplechat.mixin;

//? forge && >=1.21 && <1.21.1 {
/*import com.electronwill.nightconfig.core.file.FileWatcher;
import net.minecraft.server.dedicated.DedicatedServer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

// On 51.0.33 a config change can leave NightConfig 3.7.3's scheduler running
// after the dedicated server has saved all worlds and finished its exit routine.
@Mixin(value = DedicatedServer.class, remap = false)
abstract class ForgeWatcherShutdownMixin {
    @Inject(method = "onServerExit", at = @At("TAIL"))
    private void simplechat$stopConfigWatcher(CallbackInfo ci) {
        FileWatcher.defaultInstance().stop();
    }
}
*///?}
