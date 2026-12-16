package me.vetustus.server.simplechat.compat;

//? neoforge && >=1.21 && <=1.21.3 && luckperms {
/*import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.configuration.ServerConfigurationPacketListener;
import net.minecraft.server.network.ConfigurationTask;
import net.neoforged.neoforge.capabilities.ICapabilityProvider;

import java.util.function.Consumer;

// Implemented on ServerPlayer. A clone gets a fresh slot for LuckPerms' normal copy listener.
public interface NeoLuckPerms {
    <E, C, T> T simplechat$playerUser(ICapabilityProvider<E, C, T> provider, E entity, C context);

    static <E, C, T> ICapabilityProvider<E, C, T> perPlayer(ICapabilityProvider<E, C, T> provider) {
        return (entity, context) -> entity instanceof NeoLuckPerms player
                ? player.simplechat$playerUser(provider, entity, context)
                : provider.getCapability(entity, context);
    }

    record UserLogin(ConfigurationTask task, ServerConfigurationPacketListener listener) implements ConfigurationTask {
        @Override
        public Type type() {
            return task.type();
        }

        @Override
        public void start(Consumer<Packet<?>> sender) {
            // 5.4.139 joins its future inside start but never signals completion.
            // Let errors propagate without advancing a failed login.
            task.start(sender);
            listener.finishCurrentTask(type());
        }
    }
}
*///?}
