package me.vetustus.server.simplechat.mixin;

//? >=1.19.1 && <1.19.4 && (fabric || quilt) && luckperms {
/*import com.mojang.authlib.GameProfile;
import me.vetustus.server.simplechat.platform.Entrypoint;
import net.minecraft.core.UUIDUtil;
import net.minecraft.server.MinecraftServer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Coerce;
import org.spongepowered.asm.mixin.injection.Redirect;

import java.util.UUID;

// In 1.19.1–1.19.3 the offline profile may still be incomplete at Fabric pre-login.
// Match LP 5.4.60's lookup without changing the login profile or online checks.
@Pseudo
@Mixin(targets = "me.lucko.luckperms.fabric.listeners.FabricConnectionListener", remap = false)
abstract class OfflineProfileMixin {
    @Redirect(method = "onPreLogin", at = @At(value = "INVOKE",
            target = "Lcom/mojang/authlib/GameProfile;getId()Ljava/util/UUID;"), require = 0)
    private UUID simplechat$lookupId(GameProfile profile, @Coerce Object connection, MinecraftServer server,
                                     @Coerce Object sender, @Coerce Object synchronizer) {
        UUID id = profile.getId();
        if (id != null || server.usesAuthentication() || !"5.4.57".equals(new Entrypoint().versionOf("luckperms"))) {
            return id;
        }
        return UUIDUtil.createOfflinePlayerUUID(profile.getName());
    }
}
*///?}
