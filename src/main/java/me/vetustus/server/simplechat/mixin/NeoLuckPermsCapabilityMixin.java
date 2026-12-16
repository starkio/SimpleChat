package me.vetustus.server.simplechat.mixin;

//? neoforge && >=1.21 && <=1.21.3 && luckperms {
/*import me.vetustus.server.simplechat.compat.NeoLuckPerms;
import net.neoforged.neoforge.capabilities.EntityCapability;
import net.neoforged.neoforge.capabilities.ICapabilityProvider;
import net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyVariable;

@Mixin(value = RegisterCapabilitiesEvent.class, remap = false)
abstract class NeoLuckPermsCapabilityMixin {
    // The affected provider makes a new, uninitialised object on every lookup.
    // Keep the instance initialised by the login listener for subsequent context lookups.
    @ModifyVariable(method = "registerEntity", at = @At("HEAD"), argsOnly = true)
    private <E, C, T> ICapabilityProvider<E, C, T> simplechat$cacheUser(
            ICapabilityProvider<E, C, T> provider, EntityCapability<T, C> capability) {
        if ("luckperms:user".equals(capability.name().toString())
                && "me.lucko.luckperms.neoforge.capabilities.UserCapability".equals(capability.typeClass().getName())) {
            return NeoLuckPerms.perPlayer(provider);
        }
        return provider;
    }
}
*///?}
