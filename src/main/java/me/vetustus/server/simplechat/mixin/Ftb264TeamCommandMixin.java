package me.vetustus.server.simplechat.mixin;

//? (fabric || neoforge) && ftbteams && >=26.4 && <26.5 {
/*import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.tree.CommandNode;
import net.minecraft.commands.ParseContext;
import net.minecraft.server.level.ServerPlayer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import java.util.List;

@Pseudo
@Mixin(targets = "dev.ftb.mods.ftbteams.data.FTBTUtils", remap = false)
abstract class Ftb264TeamCommandMixin {
    @SuppressWarnings("unchecked")
    @Inject(method = "canPlayerUseCommand", at = @At("HEAD"), cancellable = true)
    private static void simplechat$check(ServerPlayer player, String path, CallbackInfoReturnable<Boolean> result) {
        Object box = player.level().getServer().getCommands().parseBox();
        CommandDispatcher<ParseContext> dispatcher =
                (CommandDispatcher<ParseContext>) ((Ftb264DispatcherAccessor)box).simplechat$dispatcher();
        CommandNode<ParseContext> node = dispatcher.findNode(List.of(path.split("\\.")));
        result.setReturnValue(node != null && node.canUse(ParseContext.of(player)));
    }
}
*///?}
