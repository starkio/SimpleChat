package me.vetustus.server.simplechat.mixin;

//? fabric && ftbteams && >=26.4 && <26.5 {
/*import me.vetustus.server.simplechat.compat.Ftb264CommandSupport;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.ParseContext;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.Shadow;

@Pseudo
@Mixin(targets = "net.fabricmc.fabric.impl.permission.ExtendedParseContext", remap = false)
abstract class Ftb264FabricParseContextMixin implements Ftb264CommandSupport.MutableOrigin {
    @Shadow @Final private ParseContext context;

    @Override public CommandSourceStack simplechat$source() {
        return context instanceof Ftb264CommandSupport.Origin origin ? origin.simplechat$source() : null;
    }

    @Override public void simplechat$setSource(CommandSourceStack source) {
        if (context instanceof Ftb264CommandSupport.MutableOrigin origin) origin.simplechat$setSource(source);
    }
}
*///?}
