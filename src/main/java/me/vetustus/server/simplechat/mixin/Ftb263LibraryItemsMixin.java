package me.vetustus.server.simplechat.mixin;

//? (fabric || quilt || neoforge) && ftbteams && >=26.3 && <26.5 {
/*import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Pseudo
@Mixin(targets = "dev.ftb.mods.ftblibrary.items.ModItems", remap = false)
abstract class Ftb263LibraryItemsMixin {
    // This initializer registers the decorative Library tab and its icon.
    // Neither entry is used by FTB Teams commands on a dedicated server.
    @Inject(method = "init()V", at = @At("HEAD"), cancellable = true)
    private static void simplechat$skipDecorativeTab(CallbackInfo info) {
        info.cancel();
    }
}
*///?}
