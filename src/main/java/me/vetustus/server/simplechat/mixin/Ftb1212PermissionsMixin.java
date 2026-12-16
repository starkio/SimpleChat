package me.vetustus.server.simplechat.mixin;

//? (fabric || quilt) && ftbteams && >=1.21.2 && <1.21.3 {
/*import net.minecraft.server.level.ServerPlayer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Pseudo
@Mixin(targets = "dev.ftb.mods.ftblibrary.net.SyncConfigToServerPacket", remap = false)
abstract class Ftb1212PermissionsMixin {
    @Redirect(method = "handle",
            at = @At(value = "INVOKE", target = "Lnet/minecraft/class_3222;method_5687(I)Z"),
            require = 1)
    private static boolean simplechat$checksSyncPermission(ServerPlayer player, int level) {
        return player.hasPermissions(level);
    }
}
*///?}
