package me.vetustus.server.simplechat.mixin;

//? (fabric || neoforge) && ftbteams && >=26.4 && <26.5 {
/*import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.TextColor;
import net.minecraft.world.scores.PlayerTeam;
import net.minecraft.world.scores.TeamColor;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

import java.util.Locale;
import java.util.Optional;

@Pseudo
@Mixin(targets = "dev.ftb.mods.ftbteams.ScoreboardTeamHelper", remap = false)
abstract class Ftb264ScoreboardColorMixin {
    // Keep FTB's existing nearest-color calculation using Minecraft's current palette.
    @Redirect(method = "getBestColor", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/ChatFormatting;getColor()Ljava/lang/Integer;"), require = 2)
    private static Integer simplechat$legacyRgb(ChatFormatting format) {
        TextColor color = TextColor.fromLegacyFormat(format);
        return color == null ? null : color.getValue();
    }

    @Redirect(method = "syncTeamProps", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/scores/PlayerTeam;setColor(Lnet/minecraft/ChatFormatting;)V"))
    private static void simplechat$setTeamColor(PlayerTeam team, ChatFormatting format) {
        team.setColor(Optional.ofNullable(TeamColor.byName(format.name().toLowerCase(Locale.ROOT))));
    }
}
*///?}
