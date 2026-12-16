package me.vetustus.server.simplechat.mixin;

import me.vetustus.server.simplechat.SimpleChat;
import me.vetustus.server.simplechat.commands.ReloadCommand;
import net.minecraft.commands.Commands;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(Commands.class)
abstract class CommandsMixin {
    //? >=26.4 {
    /*@Inject(method = "registerVanillaCommands", at = @At("RETURN"))
    private static void simplechat$commands(com.mojang.brigadier.CommandDispatcher<net.minecraft.commands.CommandSourceStack> dispatcher,
            Commands.CommandSelection selection, net.minecraft.commands.CommandBuildContext context, CallbackInfo ci) {
        SimpleChat mod = SimpleChat.instance();
        ReloadCommand.register(dispatcher, mod.config(), mod.support());
    }
    *///?} else {
    @Inject(method = "<init>", at = @At("RETURN"))
    private void simplechat$commands(CallbackInfo ci) {
        SimpleChat mod = SimpleChat.instance();
        ReloadCommand.register(((Commands) (Object) this).getDispatcher(), mod.config(), mod.support());
    }
    //?}
}
