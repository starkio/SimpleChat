package me.vetustus.server.simplechat.mixin;

//? (fabric || quilt) && ftbteams && >=1.20.5 && <1.20.6 {
/*import me.vetustus.server.simplechat.compat.Ftb1205Compatibility;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Pseudo
@Mixin(targets = "dev.ftb.mods.ftbteams.data.TeamMessageImpl", remap = false)
abstract class Ftb1205TeamMessageMixin {
    @Redirect(method = "toNBT", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/class_2561$class_2562;method_10867(Lnet/minecraft/class_2561;)Ljava/lang/String;"))
    private static String simplechat$writeMessage(Component text) {
        return Component.Serializer.toJson(text, Ftb1205Compatibility.teamRegistries());
    }

    @Redirect(method = "fromNBT", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/class_2561$class_2562;method_10877(Ljava/lang/String;)Lnet/minecraft/class_5250;"))
    private static MutableComponent simplechat$readMessage(String json) {
        return Component.Serializer.fromJson(json, Ftb1205Compatibility.teamRegistries());
    }
}
*///?}
