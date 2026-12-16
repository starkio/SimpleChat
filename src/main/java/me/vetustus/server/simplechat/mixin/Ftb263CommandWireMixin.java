package me.vetustus.server.simplechat.mixin;

//? (fabric || quilt || neoforge) && ftbteams && >=26.3 && <26.4 {
/*import com.mojang.brigadier.arguments.ArgumentType;
import com.mojang.brigadier.tree.ArgumentCommandNode;
import net.minecraft.commands.arguments.GameProfileArgument;
import net.minecraft.commands.arguments.IdentifierArgument;
import net.minecraft.network.protocol.game.ClientboundCommandsPacket;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Mixin(value = ClientboundCommandsPacket.class, remap = false)
abstract class Ftb263CommandWireMixin {
    @Redirect(method = "createEntry", at = @At(value = "INVOKE",
            target = "Lcom/mojang/brigadier/tree/ArgumentCommandNode;getType()Lcom/mojang/brigadier/arguments/ArgumentType;"))
    private static ArgumentType<?> simplechat$projectFtbArgument(ArgumentCommandNode<?, ?> node) {
        ArgumentType<?> argument = node.getType();
        return switch (argument.getClass().getName()) {
            case "dev.ftb.mods.ftbteams.command.TeamArgument" -> GameProfileArgument.gameProfile();
            case "dev.ftb.mods.ftbteams.api.property.TeamPropertyArgument" -> IdentifierArgument.id();
            default -> argument;
        };
    }
}
*///?}
