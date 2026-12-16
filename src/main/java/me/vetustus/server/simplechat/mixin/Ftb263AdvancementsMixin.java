package me.vetustus.server.simplechat.mixin;

//? (fabric || quilt || neoforge) && ftbteams && >=26.3 && <26.5 {
/*import net.minecraft.advancements.DisplayInfo;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.ItemStackTemplate;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Pseudo
@Mixin(targets = "dev.ftb.mods.ftblibrary.util.KnownServerRegistries", remap = false)
abstract class Ftb263AdvancementsMixin {
    @Redirect(method = "lambda$create$1", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/advancements/DisplayInfo;getTitle()Lnet/minecraft/network/chat/Component;"))
    private static Component simplechat$advancementTitle(DisplayInfo display) {
        return display.title();
    }

    @Redirect(method = "lambda$create$1", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/advancements/DisplayInfo;getIcon()Lnet/minecraft/world/item/ItemStackTemplate;"))
    private static ItemStackTemplate simplechat$advancementIcon(DisplayInfo display) {
        return display.icon();
    }
}
*///?}
