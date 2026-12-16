package me.vetustus.server.simplechat.mixin;

//? neoforge && ftbteams && >=26.3 && <26.4 {
/*import net.minecraft.core.registries.Registries;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredRegister;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Pseudo
@Mixin(targets = "dev.ftb.mods.ftbteams.neoforge.FTBTeamsNeoForge", remap = false)
abstract class Ftb263NeoArgumentsMixin {
    // Both registered entries are FTB command arguments. Keep their parsers
    // in the server dispatcher and project vanilla types into client packets.
    @Redirect(method = "<init>", at = @At(value = "INVOKE",
            target = "Lnet/neoforged/neoforge/registries/DeferredRegister;register(Lnet/neoforged/bus/api/IEventBus;)V"))
    private void simplechat$keepArgumentsServerSide(DeferredRegister<?> register, IEventBus bus) {
        if (!Registries.COMMAND_ARGUMENT_TYPE.equals(register.getRegistryKey())) register.register(bus);
    }
}
*///?}
