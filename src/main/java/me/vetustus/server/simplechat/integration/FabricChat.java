//? (fabric || quilt) && >=1.19.1 {
package me.vetustus.server.simplechat.integration;

import net.minecraft.network.chat.ChatType;
import net.minecraft.network.chat.PlayerChatMessage;
import net.minecraft.server.level.ServerPlayer;

import java.lang.reflect.Method;
import java.util.logging.Level;
import java.util.logging.Logger;

/** Reproduce the two Fabric hooks around our own delivery, without depending on Fabric API. */
public final class FabricChat {
    private static final String API = "net.fabricmc.fabric.api.message.v1.ServerMessageEvents";
    private static boolean absent;
    private static boolean warned;

    private FabricChat() {}

    public static boolean allow(PlayerChatMessage message, ServerPlayer player, ChatType.Bound type) {
        return invoke("ALLOW_CHAT_MESSAGE", "AllowChatMessage", "allowChatMessage", message, player, type);
    }

    public static void publish(String body, ServerPlayer player, ChatType.Bound type) {
        // Never forward the original signed payload after moderation or prefix removal.
        //? >=1.19.3 {
        PlayerChatMessage message = PlayerChatMessage.unsigned(player.getUUID(), body);
        //?} else {
        /*PlayerChatMessage message = PlayerChatMessage.unsigned(net.minecraft.network.chat.MessageSigner.create(player.getUUID()),
                new net.minecraft.network.chat.ChatMessageContent(body));
        *///?}
        invoke("CHAT_MESSAGE", "ChatMessage", "onChatMessage", message, player, type);
    }

    private static boolean invoke(String field, String listener, String method, PlayerChatMessage message,
                                  ServerPlayer player, ChatType.Bound type) {
        if (absent) return true;
        try {
            Class<?> events;
            try {
                events = Class.forName(API);
            } catch (ClassNotFoundException missing) {
                absent = true;
                return true;
            }
            java.lang.reflect.Field event = events.getField(field);
            Object invoker = event.getType().getMethod("invoker").invoke(event.get(null));
            Method call = Class.forName(API + "$" + listener)
                    .getMethod(method, PlayerChatMessage.class, ServerPlayer.class, ChatType.Bound.class);
            return !Boolean.FALSE.equals(call.invoke(invoker, message, player, type));
        } catch (ReflectiveOperationException | LinkageError | RuntimeException error) {
            if (!warned) {
                warned = true;
                Logger.getLogger("SimpleChat").log(Level.WARNING, "Fabric chat hook failed: " + field, error);
            }
            return false;
        }
    }
}
//?}
