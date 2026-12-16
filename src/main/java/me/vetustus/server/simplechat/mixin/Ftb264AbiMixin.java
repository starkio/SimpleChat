package me.vetustus.server.simplechat.mixin;

//? (fabric || neoforge) && ftbteams && >=26.4 && <26.5 {
/*import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;

@Pseudo
@Mixin(targets = {
        "dev.ftb.mods.ftblibrary.FTBLibraryCommands", "dev.ftb.mods.ftblibrary.FTBLibraryCommands$InfoBuilder",
        "dev.ftb.mods.ftblibrary.nbtedit.NBTEditResponseHandlers",
        "dev.ftb.mods.ftblibrary.config.value.DoubleValue", "dev.ftb.mods.ftblibrary.config.value.IntValue",
        "dev.ftb.mods.ftblibrary.icon.IconProperties", "dev.ftb.mods.ftblibrary.icon.Color4I",
        "dev.ftb.mods.ftblibrary.icon.MutableColor4I",
        "dev.ftb.mods.ftbteams.api.property.DoubleProperty", "dev.ftb.mods.ftbteams.api.property.IntProperty",
        "dev.ftb.mods.ftbteams.command.AddFakePlayerCommand", "dev.ftb.mods.ftbteams.command.ForceCommand",
        "dev.ftb.mods.ftbteams.command.PartyTeamCommand", "dev.ftb.mods.ftbteams.command.TeamStageCommand",
}, remap = false)
abstract class Ftb264AbiMixin {}
*///?}
