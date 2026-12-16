package me.vetustus.server.simplechat.mixin;

//? (fabric || neoforge) && ftbteams && >=26.4 && <26.5 {
/*import me.vetustus.server.simplechat.compat.Ftb264CommandSupport;
import com.mojang.brigadier.arguments.ArgumentType;
import net.minecraft.commands.arguments.SerializableArgument;
import net.minecraft.network.protocol.game.ClientboundCommandsPacket;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Mixin(ClientboundCommandsPacket.class)
abstract class Ftb264CommandWireMixin {
    @Redirect(method = "createEntry", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/commands/arguments/SerializableArgument;unwrapOrThrow(Lcom/mojang/brigadier/arguments/ArgumentType;)Lnet/minecraft/commands/arguments/SerializableArgument;"))
    private static SerializableArgument<?> simplechat$wire(ArgumentType<?> argument) {
        SerializableArgument<?> unwrapped = SerializableArgument.unwrapOrThrow(argument);
        return unwrapped instanceof Ftb264CommandSupport.LegacyArgument<?> legacy ? legacy.wire() : unwrapped;
    }
}
*///?}
