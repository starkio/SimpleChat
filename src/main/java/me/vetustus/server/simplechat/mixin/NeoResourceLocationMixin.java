package me.vetustus.server.simplechat.mixin;

//? neoforge && >=1.20.5 && <=1.20.6 && luckperms {
/*import net.minecraft.resources.ResourceLocation;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;

// LuckPerms calls the 1.21 factory names. Use the validating constructors on 1.20.5/6.
@Mixin(value = ResourceLocation.class, remap = false)
abstract class NeoResourceLocationMixin {
    @Unique
    private static ResourceLocation parse(String value) {
        return new ResourceLocation(value);
    }

    @Unique
    private static ResourceLocation fromNamespaceAndPath(String namespace, String path) {
        return new ResourceLocation(namespace, path);
    }
}
*///?}
