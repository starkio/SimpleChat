package me.vetustus.server.simplechat.mixin;

//? >=1.21.5 && <1.21.6 && luckperms {
/*import me.vetustus.server.simplechat.compat.LuckPermsEarlyConfig;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
*///?}

//? >=1.21.5 && <1.21.6 && luckperms && forge {
/*@Mixin(targets = "me.lucko.luckperms.forge.loader.ForgeLoaderPlugin", remap = false)
*///?} >=1.21.5 && <1.21.6 && luckperms && neoforge {
/*@Mixin(targets = "me.lucko.luckperms.neoforge.loader.NeoForgeLoaderPlugin", remap = false)
*///?}
//? >=1.21.5 && <1.21.6 && luckperms && (forge || neoforge) {
/*@Pseudo
abstract class EarlyConfigMixin {
    @Inject(method = "onCommonSetup", at = @At(value = "INVOKE",
            target = "Lme/lucko/luckperms/common/loader/LoaderBootstrap;onLoad()V"), require = 0)
    private void simplechat$configureBeforeBootstrap(CallbackInfo ci) throws ReflectiveOperationException {
        LuckPermsEarlyConfig.prepare(this, true);
    }
}
*///?} >=1.21.5 && <1.21.6 && luckperms {
/*@Pseudo
@Mixin(targets = "me.lucko.luckperms.common.plugin.AbstractLuckPermsPlugin", remap = false)
abstract class EarlyConfigMixin {
    @Inject(method = "skipCommandRegistration()Z", at = @At("HEAD"), require = 0)
    private void simplechat$configureBeforeCommands(CallbackInfoReturnable<Boolean> cir)
            throws ReflectiveOperationException {
        LuckPermsEarlyConfig.prepare(this, false);
    }
}
*///?}
