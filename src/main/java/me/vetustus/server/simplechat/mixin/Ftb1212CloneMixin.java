package me.vetustus.server.simplechat.mixin;

//? (fabric || quilt) && ftbteams && >=1.21.2 && <1.21.3 {
/*import net.minecraft.server.MinecraftServer;
import net.minecraft.server.TickTask;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Pseudo
@Mixin(targets = "dev.ftb.mods.ftbteams.FTBTeams", remap = false)
abstract class Ftb1212CloneMixin {
    @Redirect(method = "lambda$playerCloned$4",
            at = @At(value = "INVOKE", target = "Lnet/minecraft/server/MinecraftServer;method_18858(Ljava/lang/Runnable;)V"),
            require = 1)
    private static void simplechat$scheduleClone(MinecraftServer server, Runnable task) {
        server.schedule((TickTask) task);
    }
}
*///?}
