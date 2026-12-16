package me.vetustus.server.simplechat.api.event;

import me.vetustus.server.simplechat.api.event.PlayerChatCallback.ChatMessage;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

class PlayerChatCallbackTest {
    @Test
    void publicBridgeListenersCanUnregisterAndCannotCancelDeliveryToOtherBridges() {
        GlobalChatCallback.Event event = new GlobalChatCallback.Event();
        List<String> messages = new ArrayList<>();
        event.register((player, text) -> { throw new IllegalStateException("unavailable"); });
        Runnable remove = event.register((player, text) -> messages.add(text));
        event.publish(null, "global");
        remove.run();
        event.publish(null, "ignored");
        assertEquals(Arrays.asList("global"), messages);
    }

    @Test
    void allListenersReceiveThePreviousResultInRegistrationOrder() {
        PlayerChatCallback.Event event = new PlayerChatCallback.Event();
        assertTrue(event.isEmpty());
        assertEquals("x", event.invoker().result(null, "x").getMessage());
        List<String> observed = new ArrayList<>();
        PlayerChatCallback append = (player, text) -> {
            observed.add(text);
            return new ChatMessage(player, text + "!");
        };
        event.register(append);
        event.register((player, text) -> {
            observed.add(text);
            ChatMessage result = new ChatMessage(player, text);
            result.setMessage(text + "?");
            return result;
        });
        ChatMessage result = event.invoker().result(null, "Hello");
        assertEquals(Arrays.asList("Hello", "Hello!"), observed);
        assertEquals("Hello!?", result.getMessage());
        assertFalse(result.isCancelled());
        assertTrue(event.unregister(append));
        assertEquals("Hi?", event.invoker().result(null, "Hi").getMessage());
    }

    @Test
    void cancellationStopsTheChainAndNullTextNormalizesToEmpty() {
        PlayerChatCallback.Event event = new PlayerChatCallback.Event();
        event.register((player, text) -> {
            ChatMessage result = new ChatMessage(player, text);
            result.setMessage(null);
            result.setCancelled(true);
            return result;
        });
        event.register((player, text) -> fail("cancelled message reached the next listener"));
        ChatMessage result = event.invoker().result(null, "stop");
        assertTrue(result.isCancelled());
        assertEquals("", result.getMessage());
    }

    @Test
    void registrationsDuringDispatchOnlyAffectLaterMessages() {
        PlayerChatCallback.Event event = new PlayerChatCallback.Event();
        event.register((player, text) -> {
            event.register((other, value) -> new ChatMessage(other, value + "!"));
            return new ChatMessage(player, text);
        });
        assertEquals("a", event.invoker().result(null, "a").getMessage());
        assertEquals("b!", event.invoker().result(null, "b").getMessage());
    }

    @Test
    void brokenModerationHandlerCannotAccidentallyBroadcast() {
        PlayerChatCallback.Event event = new PlayerChatCallback.Event();
        event.register((player, text) -> null);
        assertTrue(event.invoker().result(null, "private").isCancelled());
    }
}
