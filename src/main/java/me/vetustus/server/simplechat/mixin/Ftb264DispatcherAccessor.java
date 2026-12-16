package me.vetustus.server.simplechat.mixin;

//? (fabric || neoforge) && ftbteams && >=26.4 && <26.5 {
/*import com.mojang.brigadier.CommandDispatcher;
import net.minecraft.commands.CommandBox;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;

@Mixin(CommandBox.class)
interface Ftb264DispatcherAccessor {
    @Accessor("dispatcher") CommandDispatcher<?> simplechat$dispatcher();
}
*///?}
