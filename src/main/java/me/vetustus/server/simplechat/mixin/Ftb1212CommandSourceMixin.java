package me.vetustus.server.simplechat.mixin;

//? (fabric || quilt) && ftbteams && >=1.21.2 && <1.21.3 {
/*import net.minecraft.commands.CommandSourceStack;
import net.minecraft.server.level.ServerPlayer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Pseudo
@Mixin(targets = {"dev.ftb.mods.ftbteams.data.FTBTUtils",
        "dev.ftb.mods.ftbteams.net.PlayerGUIOperationMessage"}, remap = false)
abstract class Ftb1212CommandSourceMixin {
    @Redirect(method = {"canPlayerUseCommand", "processTarget"},
            at = @At(value = "INVOKE", target = "Lnet/minecraft/class_3222;method_5671()Lnet/minecraft/class_2168;"),
            require = 1)
    private static CommandSourceStack simplechat$createPlayerSource(ServerPlayer player) {
        return player.createCommandSourceStack();
    }
}
*///?}
