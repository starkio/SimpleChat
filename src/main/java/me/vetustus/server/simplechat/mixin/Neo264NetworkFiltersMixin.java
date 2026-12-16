package me.vetustus.server.simplechat.mixin;

//? neoforge && ftbteams && >=26.4 && <26.5 {
/*import com.llamalad7.mixinextras.injector.wrapmethod.WrapMethod;
import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import net.minecraft.network.Connection;
import net.neoforged.neoforge.network.filters.NetworkFilters;
import org.spongepowered.asm.mixin.Mixin;

@Mixin(value = NetworkFilters.class, remap = false)
abstract class Neo264NetworkFiltersMixin {
    @WrapMethod(method = "injectIfNecessary")
    private static void simplechat$serializeFilterUpdate(Connection connection, Operation<Void> original) {
        // The server thread and the Netty event loop both replace the filters.
        // Hold the pipeline's monitor across both removal and insertion.
        synchronized (connection.channel().pipeline()) {
            original.call(connection);
        }
    }
}
*///?}
