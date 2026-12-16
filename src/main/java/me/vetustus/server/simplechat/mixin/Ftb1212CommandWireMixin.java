package me.vetustus.server.simplechat.mixin;

//? (fabric || quilt) && ftbteams && >=1.21.2 && <1.21.3 {
/*import com.mojang.brigadier.arguments.ArgumentType;
import com.mojang.brigadier.tree.ArgumentCommandNode;
import net.minecraft.commands.arguments.GameProfileArgument;
import net.minecraft.commands.arguments.ResourceLocationArgument;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Mixin(targets = "net.minecraft.network.protocol.game.ClientboundCommandsPacket$ArgumentNodeStub")
abstract class Ftb1212CommandWireMixin {
    // The packet describes these two arguments using vanilla parsers. The live
    // dispatcher still validates identifiers, membership, and permissions through FTB.
    @Redirect(method = "<init>(Lcom/mojang/brigadier/tree/ArgumentCommandNode;)V",
            at = @At(value = "INVOKE",
                    target = "Lcom/mojang/brigadier/tree/ArgumentCommandNode;getType()Lcom/mojang/brigadier/arguments/ArgumentType;",
                    remap = false),
            require = 1)
    private static ArgumentType<?> simplechat$describeFtbArgument(ArgumentCommandNode<?, ?> node) {
        ArgumentType<?> original = node.getType();
        switch (original.getClass().getName()) {
            case "dev.ftb.mods.ftbteams.data.TeamArgument":
                return GameProfileArgument.gameProfile();
            case "dev.ftb.mods.ftbteams.api.property.TeamPropertyArgument":
                return ResourceLocationArgument.id();
            default:
                return original;
        }
    }
}
*///?}
