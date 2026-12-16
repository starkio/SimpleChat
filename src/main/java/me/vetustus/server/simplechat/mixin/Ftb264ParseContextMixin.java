package me.vetustus.server.simplechat.mixin;

//? (fabric || neoforge) && ftbteams && >=26.4 && <26.5 {
/*import me.vetustus.server.simplechat.compat.Ftb264CommandSupport;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.ParseContext;
import net.minecraft.server.level.ServerPlayer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(ParseContext.class)
interface Ftb264ParseContextMixin {
    @Inject(method = "of(Lnet/minecraft/commands/CommandSourceStack;)Lnet/minecraft/commands/ParseContext;",
            at = @At("RETURN"))
    private static void simplechat$source(CommandSourceStack source, CallbackInfoReturnable<ParseContext> result) {
        if (result.getReturnValue() instanceof Ftb264CommandSupport.MutableOrigin origin) {
            origin.simplechat$setSource(source);
        }
    }

    @Inject(method = "of(Lnet/minecraft/server/level/ServerPlayer;)Lnet/minecraft/commands/ParseContext;",
            at = @At("RETURN"))
    private static void simplechat$player(ServerPlayer player, CallbackInfoReturnable<ParseContext> result) {
        if (result.getReturnValue() instanceof Ftb264CommandSupport.MutableOrigin origin) {
            origin.simplechat$setSource(player.createCommandSourceStack());
        }
    }
}
*///?}
