package me.vetustus.server.simplechat.mixin;

//? (fabric || quilt) && ftbteams && >=1.21.2 && <1.21.3 {
/*import net.minecraft.commands.synchronization.ArgumentTypeInfo;
import net.minecraft.resources.ResourceLocation;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Pseudo
@Mixin(targets = "dev.ftb.mods.ftbteams.fabric.FTBTeamsFabric", remap = false)
abstract class Ftb1212ArgumentsMixin {
    // The dispatcher retains the original parsers. Only the two FTB argument
    // serializers are omitted from the dedicated server's synchronized registry.
    @Redirect(method = "onInitialize()V", at = @At(value = "INVOKE",
            target = "Lnet/fabricmc/fabric/api/command/v2/ArgumentTypeRegistry;registerArgumentType(Lnet/minecraft/class_2960;Ljava/lang/Class;Lnet/minecraft/class_2314;)V"),
            require = 2, allow = 2)
    private void simplechat$keepFtbArgumentsOnServer(ResourceLocation id, Class<?> type, ArgumentTypeInfo<?, ?> info) {
        if (!"ftbteams:team".equals(id.toString()) && !"ftbteams:team_property".equals(id.toString())) {
            throw new IllegalStateException("Unexpected FTB Teams argument " + id);
        }
    }
}
*///?}
