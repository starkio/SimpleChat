package me.vetustus.server.simplechat.integration;

import me.vetustus.server.simplechat.api.Placeholders;
import me.vetustus.server.simplechat.compat.Compat;
import me.vetustus.server.simplechat.platform.Platform;
import org.junit.jupiter.api.Test;

import java.util.UUID;
import java.util.Collections;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.function.Function;

import static org.junit.jupiter.api.Assertions.*;

class IntegrationsTest {
    private static boolean isPlaceholderProvider(String id) {
        return "placeholder-api".equals(id) || "placeholder_api_neoforge".equals(id);
    }

    @Test
    void floorsFollowNumericBuildsAndLoaderSuffixes() {
        assertTrue(IntegrationSupport.atLeast("5.4.102", "v5.4.88-fabric"));
        assertTrue(IntegrationSupport.atLeast("5.4.88+mc1.20.1", "v5.4.88-forge"));
        assertFalse(IntegrationSupport.atLeast("5.4.9", "v5.4.88-fabric"));
        assertFalse(IntegrationSupport.atLeast("1802.2.10-build.9", "1802.2.10-build.65"));
        assertTrue(IntegrationSupport.atLeast("1802.2.11", "1802.2.10-build.65"));
        assertFalse(IntegrationSupport.atLeast(null, "5.4.88"));
        assertFalse(IntegrationSupport.atLeast("unknown", "5.4.88"));
    }

    @Test
    void absentOrIncompatibleModsDoNotTriggerAnApiCall() {
        AtomicInteger reads = new AtomicInteger();
        Platform platform = new Platform() {
            public java.nio.file.Path configDirectory() { throw new AssertionError(); }
            public boolean isLoaded(String id) { return id.equals("luckperms"); }
            public String versionOf(String id) { reads.incrementAndGet(); return "5.4.9"; }
        };
        IntegrationSupport enabled = new IntegrationSupport(platform, Collections.singletonMap("luckperms", "5.4.88"));
        assertFalse(enabled.test("ftbteams"));
        assertFalse(enabled.test("luckperms"));
        assertFalse(enabled.test("luckperms"));
        assertEquals(1, reads.get());
        assertFalse(new IntegrationSupport(platform, Collections.emptyMap()).test("luckperms"));
        assertEquals(1, reads.get());
    }

    @Test
    void missingModsAreOptional() {
        Integrations integrations = new Integrations(id -> false, (key, player) -> fail("PB4 should not run"));
        Function<String, String> lookup = integrations.placeholders(null, UUID.randomUUID(), "Test");
        assertEquals("Test", lookup.apply("player"));
        assertEquals("Test", lookup.apply("player:name"));
        for (String key : new String[]{"ftbteam", "lp_prefix", "lp_suffix", "lp_group",
                "ftbteams:team", "luckperms:prefix", "luckperms:suffix", "luckperms:primary_group_name"}) {
            assertEquals("", lookup.apply(key));
            assertThrows(IllegalArgumentException.class, () -> Placeholders.register(key, p -> "spoof"));
        }
        assertNull(lookup.apply("test:value"));
        assertNull(lookup.apply("unknown"));
    }

    @Test
    void pb4ResolvesOneTokenAtATimeAndPreservesComponentsAndAliases() {
        AtomicInteger calls = new AtomicInteger();
        Integrations integrations = new Integrations(IntegrationsTest::isPlaceholderProvider, (key, player) -> {
            calls.incrementAndGet();
            switch (key) {
                case "server:mod_version placeholder-api": return Compat.literal("2.1.3");
                case "luckperms:prefix": return Compat.literal("&aAdmin");
                case "ftbteams:team": return Compat.literal("Blue %player:name%");
                default: return null;
            }
        });
        Integrations.Lookup lookup = integrations.lookup(null, UUID.randomUUID(), "Test");
        assertEquals("2.1.3", lookup.apply("server:mod_version placeholder-api"));
        assertEquals("&aAdmin", lookup.apply("lp_prefix"));
        assertNull(lookup.component("luckperms:prefix"));
        assertEquals("Blue %player:name%", lookup.apply("ftbteams:team"));
        assertEquals("Blue %player:name%", lookup.apply("ftbteam"));
        assertNotNull(lookup.component("ftbteam"));
        assertSame(lookup.component("ftbteam"), lookup.component("ftbteams:team"));
        assertEquals(3, calls.get());
    }

    @Test
    void incompatibleOrFailedProviderDoesNotBreakBuiltins() {
        Integrations integrations = new Integrations(IntegrationsTest::isPlaceholderProvider, (key, player) -> {
            if (key.equals("player:name")) throw new NoSuchMethodException("wrong API");
            throw new IllegalStateException("broken provider");
        });
        Integrations.Lookup lookup = integrations.lookup(null, UUID.randomUUID(), "Test");
        assertEquals("Test", lookup.apply("player:name"));
        assertEquals("", lookup.apply("luckperms:prefix"));
        assertEquals("", lookup.apply("ftbteam"));
        assertEquals("", lookup.apply("test:broken"));
        assertNull(lookup.component("player:name"));
    }

    @Test
    void customResolversCanBeRemovedAndAreCachedOnlyForOneMessage() {
        Integrations integrations = new Integrations(id -> false);
        AtomicInteger calls = new AtomicInteger();
        Runnable remove = Placeholders.register("custom:key", player -> "text " + calls.incrementAndGet());
        try {
            assertThrows(IllegalArgumentException.class, () -> Placeholders.register("player", p -> "spoof"));
            assertThrows(IllegalArgumentException.class, () -> Placeholders.register("custom:key", p -> ""));
            Function<String, String> lookup = integrations.placeholders(null, UUID.randomUUID(), "Test");
            assertEquals("text 1", lookup.apply("custom:key"));
            assertEquals("text 1", lookup.apply("custom:key"));
            assertEquals("text 2", integrations.placeholders(null, UUID.randomUUID(), "Test").apply("custom:key"));
        } finally {
            remove.run();
        }
        assertNull(Placeholders.resolve("custom:key", null));
    }
}
