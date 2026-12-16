package me.vetustus.server.simplechat.mixin;

//? neoforge && >=1.21 && <=1.21.3 && luckperms {
/*import me.vetustus.server.simplechat.compat.NeoLuckPerms;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.capabilities.ICapabilityProvider;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;

@Mixin(value = ServerPlayer.class, remap = false)
abstract class NeoLuckPermsPlayerMixin implements NeoLuckPerms {
    @Unique private Object simplechat$lpUser;

    @Override
    @SuppressWarnings("unchecked")
    public synchronized <E, C, T> T simplechat$playerUser(ICapabilityProvider<E, C, T> provider, E entity, C context) {
        if (simplechat$lpUser == null) simplechat$lpUser = provider.getCapability(entity, context);
        return (T) simplechat$lpUser;
    }
}
*///?}
