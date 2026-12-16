package me.vetustus.server.simplechat.mixin;

//? forge && >=1.19 && <1.19.1 && luckperms {
/*import net.minecraft.world.entity.player.Player;
import net.minecraftforge.event.entity.player.PlayerEvent;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;

// Forge 41.1 replaced getPlayer() with the covariant getEntity(). LuckPerms
// 5.4.36 calls the old name on LoadFromFile, Clone, dimension change and logout.
@Mixin(value = PlayerEvent.class, remap = false)
abstract class ForgePlayerEventMixin {
    @Unique
    public Player getPlayer() {
        return ((PlayerEvent) (Object) this).getEntity();
    }
}
*///?}
