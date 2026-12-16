package me.vetustus.server.simplechat.mixin;

//? (fabric || neoforge) && ftbteams && >=26.4 && <26.5 {
/*import me.vetustus.server.simplechat.compat.Ftb264CommandSupport;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.ServerPlayerSuggestionContext;
import net.minecraft.server.level.ServerPlayer;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;

@Mixin(ServerPlayerSuggestionContext.class)
abstract class Ftb264SuggestionSourceMixin implements Ftb264CommandSupport.Origin {
    @Shadow @Final private ServerPlayer serverPlayer;
    @Override public CommandSourceStack simplechat$source() {
        return serverPlayer.createCommandSourceStack();
    }
}
*///?}
