package me.vetustus.server.simplechat.chat;

import com.google.gson.Gson;
import me.vetustus.server.simplechat.ChatConfig;
import me.vetustus.server.simplechat.chat.ChatRouter.Route;
import org.junit.jupiter.api.Test;

import static me.vetustus.server.simplechat.chat.ChatRouter.Channel.*;
import static me.vetustus.server.simplechat.chat.ChatRouter.route;
import static org.junit.jupiter.api.Assertions.*;

class ChatRouterTest {
    private final Gson gson = new Gson();

    @Test
    void localRangeIsInclusiveAndDimensionBound() {
        ChatConfig config = new ChatConfig();
        Route local = route(config, "Привет");
        assertEquals(LOCAL, local.channel());
        assertEquals("Привет", local.text());
        assertEquals(config.getLocalChatFormat(), local.format());
        assertTrue(local.accepts(true, 0));
        assertTrue(local.accepts(true, 100 * 100));
        assertFalse(local.accepts(true, Math.nextUp(10000.0)));
        assertFalse(local.accepts(false, 0));
        assertFalse(local.accepts(true, Double.NaN));
        assertTrue(local.notifyWhenAlone(0));
        assertFalse(local.notifyWhenAlone(1));
    }

    @Test
    void radiiDoNotOverflowAndCanBeZero() {
        Route large = route(gson.fromJson("{\"chat_range\":100000}", ChatConfig.class), "test");
        assertTrue(large.accepts(true, 10_000_000_000d));
        assertFalse(large.accepts(true, 10_000_000_001d));
        Route zero = route(gson.fromJson("{\"chat_range\":0}", ChatConfig.class), "test");
        assertTrue(zero.accepts(true, 0));
        assertFalse(zero.accepts(true, 0.01));
    }

    @Test
    void globalAndWorldUseExactlyOnePrefixAndSeparateTemplates() {
        ChatConfig config = gson.fromJson("{\"enable_world_chat\":true}", ChatConfig.class);
        Route global = route(config, "!#hello");
        assertEquals(GLOBAL, global.channel());
        assertEquals("#hello", global.text());
        assertEquals(config.getGlobalChatFormat(), global.format());
        assertTrue(global.accepts(false, 50_000));
        assertFalse(global.notifyWhenAlone(0));
        Route world = route(config, "#!hello");
        assertEquals(WORLD, world.channel());
        assertEquals("!hello", world.text());
        assertEquals(config.getWorldChatFormat(), world.format());
        assertTrue(world.accepts(true, 50_000));
        assertFalse(world.accepts(false, 0));
        assertFalse(world.notifyWhenAlone(0));
        assertEquals("", route(config, "#").text());
        assertEquals(LOCAL, route(config, "no prefix!").channel());
    }

    @Test
    void disabledChannelPrefixRemainsLiteral() {
        ChatConfig config = gson.fromJson("{\"enable_global_chat\":false,\"enable_world_chat\":true,"
                + "\"no_players_nearby_text\":\"\"}", ChatConfig.class);
        Route local = route(config, "!still local");
        assertEquals(LOCAL, local.channel());
        assertEquals("!still local", local.text());
        assertFalse(local.accepts(false, 0));
        assertFalse(local.notifyWhenAlone(0));
        assertEquals("#literal", route(new ChatConfig(), "#literal").text());
        assertEquals(WORLD, route(config, "#world").channel());
    }

    @Test
    void disablingGlobalAndWorldKeepsLocalRangeAndDimension() {
        ChatConfig config = gson.fromJson("{\"enable_global_chat\":false,\"enable_world_chat\":false}", ChatConfig.class);
        Route local = route(config, "!hello");
        assertEquals(LOCAL, local.channel());
        assertEquals("!hello", local.text());
        assertFalse(local.accepts(false, 0));
        assertFalse(local.accepts(true, 100_000));
        assertTrue(local.notifyWhenAlone(0));
    }

    @Test
    void explicitChannelsOverrideDefaultAndOnlyConsumeOnePrefix() {
        ChatConfig global = gson.fromJson("{\"default_chat\":\"global\",\"enable_world_chat\":true}", ChatConfig.class);
        assertEquals(GLOBAL, route(global, "a").channel());
        assertEquals("a", route(global, "a").text());
        assertEquals(WORLD, route(global, "#a").channel());
        assertEquals("!a", route(global, "!!a").text());
        ChatConfig world = gson.fromJson("{\"default_chat\":\"world\",\"enable_world_chat\":true,"
                + "\"enable_local_chat\":false}", ChatConfig.class);
        assertEquals(WORLD, route(world, "a").channel());
        assertEquals("a", route(world, "a").text());
        assertEquals(GLOBAL, route(world, "!a").channel());
        assertFalse(route(world, "a").accepts(false, 0));
    }

    @Test
    void disabledRoutesDoNotFallBackToABroaderChannel() {
        ChatConfig localOff = gson.fromJson("{\"enable_local_chat\":false}", ChatConfig.class);
        Route blocked = route(localOff, "private");
        assertEquals(DISABLED, blocked.channel());
        assertFalse(blocked.accepts(true, 0));
        assertFalse(blocked.notifyWhenAlone(0));
        assertEquals(GLOBAL, route(localOff, "!public").channel());
        ChatConfig global = gson.fromJson("{\"default_chat\":\"global\"}", ChatConfig.class);
        assertEquals(DISABLED, route(global, "#world").channel());
        ChatConfig worldOff = gson.fromJson("{\"default_chat\":\"world\"}", ChatConfig.class);
        assertEquals(DISABLED, route(worldOff, "private").channel());
        assertEquals(GLOBAL, route(worldOff, "!public").channel());
    }
}
