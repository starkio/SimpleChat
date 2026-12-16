package me.vetustus.server.simplechat.api.event;

import net.minecraft.server.level.ServerPlayer;

import java.util.Objects;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.logging.Level;
import java.util.logging.Logger;

/** Post-delivery hook for public chat bridges. Text is final, without the channel prefix. */
@FunctionalInterface
public interface GlobalChatCallback {
    Event EVENT = new Event();

    void onMessage(ServerPlayer sender, String text);

    final class Event {
        private final CopyOnWriteArrayList<GlobalChatCallback> listeners = new CopyOnWriteArrayList<>();

        public Runnable register(GlobalChatCallback listener) {
            listeners.add(Objects.requireNonNull(listener));
            return () -> listeners.remove(listener);
        }

        public void publish(ServerPlayer sender, String text) {
            for (GlobalChatCallback listener : listeners) {
                try {
                    listener.onMessage(sender, text);
                } catch (RuntimeException | LinkageError error) {
                    Logger.getLogger("SimpleChat").log(Level.WARNING, "Global chat listener failed", error);
                }
            }
        }
    }
}
