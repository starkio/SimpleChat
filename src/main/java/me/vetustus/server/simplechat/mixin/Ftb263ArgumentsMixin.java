package me.vetustus.server.simplechat.mixin;

//? (fabric || quilt) && ftbteams && >=26.3 && <26.4 {
/*import net.minecraft.commands.synchronization.ArgumentTypeInfo;
import net.minecraft.resources.Identifier;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Pseudo
@Mixin(targets = "dev.ftb.mods.ftbteams.fabric.FTBTeamsFabric", remap = false)
abstract class Ftb263ArgumentsMixin {
    // The FTB parsers stay in the server dispatcher. Only their registry
    // entries are omitted because the client command tree uses vanilla types.
    @Redirect(method = "onInitialize()V", at = @At(value = "INVOKE",
            target = "Lnet/fabricmc/fabric/api/command/v2/ArgumentTypeRegistry;registerArgumentType(Lnet/minecraft/resources/Identifier;Ljava/lang/Class;Lnet/minecraft/commands/synchronization/ArgumentTypeInfo;)V"),
            require = 2)
    private void simplechat$keepArgumentsServerSide(Identifier id, Class<?> type, ArgumentTypeInfo<?, ?> info) {
        if (!"ftbteams:team".equals(id.toString()) && !"ftbteams:team_property".equals(id.toString())) {
            throw new IllegalStateException("Unexpected FTB Teams argument " + id);
        }
    }
}
*///?}
