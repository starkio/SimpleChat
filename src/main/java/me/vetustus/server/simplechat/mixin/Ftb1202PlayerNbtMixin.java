package me.vetustus.server.simplechat.mixin;

//? (fabric || quilt) && ftbteams && >=1.20.2 && <1.20.3 {
/*import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.FriendlyByteBuf;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Pseudo
@Mixin(targets = "dev.ftb.mods.ftbteams.client.KnownClientPlayerNet", remap = false)
abstract class Ftb1202PlayerNbtMixin {
    @Redirect(method = "write(Ldev/ftb/mods/ftbteams/api/client/KnownClientPlayer;Lnet/minecraft/class_2540;)V",
            at = @At(value = "INVOKE",
                    target = "Lnet/minecraft/class_2540;method_10794(Lnet/minecraft/class_2487;)Lnet/minecraft/class_2540;"),
            require = 1)
    private static FriendlyByteBuf simplechat$writePlayerTag(FriendlyByteBuf buffer, CompoundTag tag) {
        return buffer.writeNbt(tag);
    }
}
*///?}
