package me.vetustus.server.simplechat.mixin;

//? (fabric || quilt) && ftbteams && >=1.21.2 && <1.21.3 {
/*import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Pseudo
@Mixin(targets = "dev.ftb.mods.ftblibrary.items.ModItems", remap = false)
abstract class Ftb1212IconsMixin {
    // The only consumer of icon_item is FTB Library's decorative creative tab.
    // Registering it on a dedicated server would require FTB Library on every client.
    @Inject(method = "init()V", at = @At("HEAD"), cancellable = true, require = 1)
    private static void simplechat$skipDedicatedCreativeTab(CallbackInfo ci) {
        ci.cancel();
    }
}
*///?}
