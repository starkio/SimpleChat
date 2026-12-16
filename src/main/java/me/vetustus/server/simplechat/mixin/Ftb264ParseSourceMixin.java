package me.vetustus.server.simplechat.mixin;

//? (fabric || neoforge) && ftbteams && >=26.4 && <26.5 {
/*import me.vetustus.server.simplechat.compat.Ftb264CommandSupport;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.ParseContext;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;

@Mixin(ParseContext.Simple.class)
abstract class Ftb264ParseSourceMixin implements Ftb264CommandSupport.MutableOrigin {
    @Unique private CommandSourceStack simplechat$source;
    @Override public CommandSourceStack simplechat$source() { return simplechat$source; }
    @Override public void simplechat$setSource(CommandSourceStack source) { simplechat$source = source; }
}
*///?}
