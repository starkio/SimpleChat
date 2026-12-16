package me.vetustus.server.simplechat.mixin;

//? forge && >=1.21 && <=1.21.5 && luckperms {
/*import net.minecraft.resources.ResourceLocation;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;

// These LuckPerms builds use the old SRG factory name only in UserCapability.
// Expose a forwarding alias without replacing an existing method or weakening ID validation.
@Mixin(value = ResourceLocation.class, remap = false)
abstract class ForgeLuckPermsMixin {
    @Unique
    private static ResourceLocation m_339182_(String namespace, String path) {
        return ResourceLocation.fromNamespaceAndPath(namespace, path);
    }
}
*///?}
