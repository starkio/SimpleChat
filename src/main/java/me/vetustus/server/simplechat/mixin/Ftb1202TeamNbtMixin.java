package me.vetustus.server.simplechat.mixin;

//? (fabric || quilt) && ftbteams && >=1.20.2 && <1.20.3 {
/*import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.FriendlyByteBuf;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Pseudo
@Mixin(targets = "dev.ftb.mods.ftbteams.data.ClientTeam", remap = false)
abstract class Ftb1202TeamNbtMixin {
    // writeNbt accepts Tag since 1.20.2. Pass the original compound to the game.
    @Redirect(method = "write(Lnet/minecraft/class_2540;Z)V", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/class_2540;method_10794(Lnet/minecraft/class_2487;)Lnet/minecraft/class_2540;"),
            require = 1)
    private FriendlyByteBuf simplechat$writeTeamTag(FriendlyByteBuf buffer, CompoundTag tag) {
        return buffer.writeNbt(tag);
    }
}
*///?}
