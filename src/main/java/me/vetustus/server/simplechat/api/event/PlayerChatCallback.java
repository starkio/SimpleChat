package me.vetustus.server.simplechat.api.event;

import net.minecraft.server.level.ServerPlayer;

import java.util.Objects;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.logging.Level;
import java.util.logging.Logger;

/**
 * Callback for when a player writes something to the chat.
 *
 * <p>To work with the chat, you need to register a listener and implement a callback.</p>
 *
 * <p>All actions are performed through a special {@link ChatMessage} object.</p>
 *
 * <pre><code>
 * // Prohibits players from writing messages by canceling an event.
 * PlayerChatCallback.EVENT.register((player, message) -> {
 *      PlayerChatCallback.ChatMessage chatMessage = new PlayerChatCallback.ChatMessage(player, message);
 *      chatMessage.setCancelled(true);
 *      return chatMessage;
 * });
 * </code></pre>
 */
@FunctionalInterface
public interface PlayerChatCallback {
    Event EVENT = new Event();

    ChatMessage result(ServerPlayer player, String message);

    /** Listeners run in registration order on a snapshot. Cancellation stops the chain. */
    final class Event {
        private static final Logger LOG = Logger.getLogger("SimpleChat");
        private final CopyOnWriteArrayList<PlayerChatCallback> listeners = new CopyOnWriteArrayList<>();
        private final PlayerChatCallback invoker = this::dispatch;

        public void register(PlayerChatCallback listener) {
            listeners.add(Objects.requireNonNull(listener));
        }

        public boolean unregister(PlayerChatCallback listener) {
            return listeners.remove(listener);
        }

        public boolean isEmpty() {
            return listeners.isEmpty();
        }

        public PlayerChatCallback invoker() {
            return invoker;
        }

        private ChatMessage dispatch(ServerPlayer player, String text) {
            ChatMessage message = new ChatMessage(player, text);
            for (PlayerChatCallback listener : listeners) {
                try {
                    ChatMessage result = listener.result(player, message.getMessage());
                    if (result == null) {
                        LOG.warning("SimpleChat listener returned null. Message cancelled.");
                        message.setCancelled(true);
                        break;
                    }
                    message.setMessage(result.getMessage());
                    message.setCancelled(result.isCancelled());
                } catch (RuntimeException | LinkageError ex) {
                    // A broken moderation hook must never turn into an unrestricted broadcast.
                    LOG.log(Level.WARNING, "SimpleChat listener failed. Message cancelled.", ex);
                    message.setCancelled(true);
                }
                if (message.isCancelled()) break;
            }
            return message;
        }
    }

    /**
     * Object for determining the further behavior of the event.
     *
     * <p>With it, the message text can be changed or the message may not be sent at all.</p>
     *
     * <pre><code>
     * // Example showing how to change the message text
     * PlayerChatCallback.ChatMessage chatMessage = new PlayerChatCallback.ChatMessage (player, message);
     * if ("Hello!".equalsIgnoreCase(chatMessage.getMessage()))
     *      chatMessage.setMessage("Bye!");
     * </code></pre>
     */
    class ChatMessage {
        private final ServerPlayer sender;
        private String message;
        private boolean isCancelled = false;

        public ChatMessage(ServerPlayer sender, String message) {
            this.sender = sender;
            this.message = message == null ? "" : message;
        }

        /**
         * Get the player who sent the message.
         *
         * @return the sender of the message
         */
        public ServerPlayer getPlayer() {
            return this.sender;
        }

        /**
         * Get the message text.
         * It should be understood that the method will return a new text if the message is changed via setMessage.
         *
         * @return the message text to send
         */
        public String getMessage() {
            return this.message;
        }

        /**
         * Set a new message text.
         * If the new text is <i>null</i>, the message text will be set as an empty string ("").
         *
         * @param message new message
         */
        public void setMessage(String message) {
            this.message = message == null ? "" : message;
        }

        /**
         * Whether the message was canceled.
         *
         * @return true if the event is canceled and the message is not sent, otherwise false
         */
        public boolean isCancelled() {
            return this.isCancelled;
        }

        /**
         * Whether to cancel sending the message.
         * If you cancel, the message will simply not be sent to the players.
         *
         * @param isCancelled true or false
         */
        public void setCancelled(boolean isCancelled) {
            this.isCancelled = isCancelled;
        }
    }
}
