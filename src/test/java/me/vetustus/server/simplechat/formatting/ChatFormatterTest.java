package me.vetustus.server.simplechat.formatting;

import me.vetustus.server.simplechat.ChatColor;
import me.vetustus.server.simplechat.formatting.ChatFormatter.Segment;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.stream.Collectors;

import static me.vetustus.server.simplechat.formatting.ChatFormatter.format;
import static org.junit.jupiter.api.Assertions.*;

class ChatFormatterTest {
    @Test
    void playerTextAndPlaceholderValuesAreNeverReparsed() {
        String input = "Привет 🌍 $1 \\ \"quoted\" %lp_prefix% %server:run% <red>&a!";
        List<String> requested = new ArrayList<>();
        List<Segment> parts = format("&7%player%: %message% %custom%", input, key -> {
            requested.add(key);
            return key.equals("player") ? "Test" : "$1\\&b%message%";
        });
        assertEquals(Arrays.asList("player", "custom"), requested);
        assertEquals("Test: " + input + " $1\\&b%message%", text(parts));
        assertEquals(2, parts.size());
        assertTrue(parts.get(0).nickname());
        assertFalse(parts.get(1).nickname());
        assertEquals(Integer.valueOf(0xAAAAAA), parts.get(0).color());
    }

    @Test
    void playerInputCannotSetFormattingEvenWithSectionSigns() {
        String input = "&cHi §Lworld <red>%server:run%";
        List<Segment> parts = format("&e%message%!", input, key -> fail("unexpected placeholder"));
        assertEquals("&cHi &Lworld <red>%server:run%!", text(parts));
        assertEquals(1, parts.size());
        assertFalse(parts.get(0).bold());
        assertEquals(Integer.valueOf(0xFFFF55), parts.get(0).color());
    }

    @Test
    void onlyNameTokensAreClickableAndSuggestionsNeverIncludePlayerInput() {
        List<Segment> parts = format("&e%luckperms:prefix%%player:name%: %message%", "Alex",
                key -> key.equals("player:name") ? "Alex" : "&cAdmin ");
        assertEquals("Admin Alex: Alex", text(parts));
        assertFalse(parts.get(0).nickname());
        assertTrue(parts.get(1).nickname());
        assertFalse(parts.get(2).nickname());
        assertEquals(Integer.valueOf(0xFFFF55), parts.get(1).color());
        assertEquals("/msg Alex ", ChatFormatter.suggestion("/msg %player% %message%", k -> "Alex"));
        assertEquals("", ChatFormatter.suggestion("\n/other", k -> "Alex"));
        assertEquals("", ChatFormatter.suggestion("", k -> "Alex"));
    }

    @Test
    void legacyColorsStylesAndHex() {
        List<Segment> parts = format("§a&l&n&o&k&mA&rB&#FF0088C&x&1&2&A&B&E&FD", "", key -> null);
        assertEquals("ABCD", text(parts));
        Segment a = parts.get(0);
        assertEquals(Integer.valueOf(0x55FF55), a.color());
        assertTrue(a.bold() && a.underlined() && a.italic() && a.obfuscated() && a.strikethrough());
        assertNull(parts.get(1).color());
        assertFalse(parts.get(1).bold());
        assertEquals(Integer.valueOf(0xFF0088), parts.get(2).color());
        assertEquals(Integer.valueOf(0x12ABEF), parts.get(3).color());
        assertEquals("&#ggffff &z &", text(format("&#ggffff &z &", "", key -> null)));
        assertEquals("§aHi &z&", ChatColor.translateChatColors('&', "&AHi &z&"));
        assertEquals("", ChatColor.translateChatColors('&', null));
    }

    @Test
    void templateTagsNestAndDoNotConsumeUnknownTags() {
        List<Segment> parts = format("<bold>A<#123456>B</#123456>C</bold><message>", "", key -> null);
        assertEquals("ABC<message>", text(parts));
        assertTrue(parts.get(1).bold());
        assertEquals(Integer.valueOf(0x123456), parts.get(1).color());
        assertNull(parts.get(2).color());
        assertFalse(parts.get(3).bold());
    }

    @Test
    void handlesAllLegacyPlaceholdersAndExternalTokensAsSingleSubstitutions() {
        List<Segment> parts = format("%lp_group% %lp_prefix%%player%%lp_suffix% %ftbteam% %message% %test:value param% %unknown%",
                "msg", key -> {
                    switch (key) {
                        case "lp_group": return "admin";
                        case "lp_prefix": return "&d[";
                        case "player": return "Player";
                        case "lp_suffix": return "]&r";
                        case "ftbteam": return "&c$1\\%message%";
                        case "test:value param": return "external";
                        default: return null;
                    }
                });
        assertEquals("admin [Player] &c$1\\%message% msg external %unknown%", text(parts));
        assertEquals(Integer.valueOf(0xFF55FF), parts.stream().filter(p -> "[".equals(p.text())).findFirst().get().color());
    }

    private static String text(List<Segment> parts) {
        return parts.stream().map(Segment::text).collect(Collectors.joining());
    }
}
