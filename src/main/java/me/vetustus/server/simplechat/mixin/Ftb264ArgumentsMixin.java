package me.vetustus.server.simplechat.mixin;

//? (fabric || neoforge) && ftbteams && >=26.4 && <26.5 {
/*import me.vetustus.server.simplechat.compat.Ftb264CommandSupport;
import com.mojang.brigadier.arguments.ArgumentType;
import com.mojang.brigadier.builder.RequiredArgumentBuilder;
import net.minecraft.commands.CommandSourceStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Pseudo
@Mixin(targets = {
        "dev.ftb.mods.ftbteams.command.AddFakePlayerCommand", "dev.ftb.mods.ftbteams.command.ForceCommand",
        "dev.ftb.mods.ftbteams.command.FTBTeamsCommands",
        "dev.ftb.mods.ftbteams.command.MessageCommand", "dev.ftb.mods.ftbteams.command.PartyTeamCommand",
        "dev.ftb.mods.ftbteams.command.ServerTeamCommand",
        "dev.ftb.mods.ftbteams.command.TeamStageCommand", "dev.ftb.mods.ftblibrary.FTBLibraryCommands",
}, remap = false)
abstract class Ftb264ArgumentsMixin {
    @Redirect(method = "*", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/commands/Commands;argument(Ljava/lang/String;Lcom/mojang/brigadier/arguments/ArgumentType;)Lcom/mojang/brigadier/builder/RequiredArgumentBuilder;"),
            require = 0)
    private static <T> RequiredArgumentBuilder<CommandSourceStack, T> simplechat$argument(String name, ArgumentType<T> original) {
        return Ftb264CommandSupport.argument(name, original);
    }
}
*///?}
