package me.vetustus.server.simplechat.config;

import com.google.gson.Gson;
import com.google.gson.JsonObject;
import me.vetustus.server.simplechat.ChatConfig;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.stream.Collectors;
import java.util.stream.Stream;

import static org.junit.jupiter.api.Assertions.*;

class ConfigStoreTest {
    @TempDir Path directory;

    @Test
    void createsMissingFileAndPublishesOnlyCompleteSnapshots() throws IOException {
        Path path = directory.resolve(ChatConfig.CONFIG_PATH);
        ConfigStore store = new ConfigStore(path);
        ChatConfig first = store.load();
        assertSame(first, store.current());
        assertTrue(first.isChatModEnabled());
        assertTrue(first.isLocalChatEnabled());
        assertTrue(first.isGlobalChatEnabled());
        assertFalse(first.isWorldChatEnabled());
        assertEquals("local", first.getDefaultChat());
        assertEquals("/msg %player% ", first.getNicknameClickAction());
        assertTrue(first.getLocalChatFormat().contains("%ftbteams:team%"));
        assertTrue(first.getGlobalChatFormat().contains("%luckperms:prefix%"));
        assertEquals(100, first.getRadius());
        assertEquals(10_000L, first.getChatRange());
        String json = read(path);
        assertFalse(json.contains("no_players_nearby_message"));
        assertFalse(json.contains("no_players_nearby_action_bar"));
        assertFalse(json.contains("enable_chat_colors"));
        assertTrue(json.contains("!<message>"));
        String updated = json.replace("\"chat_range\": 100", "\"chat_range\": 3");
        write(path, updated);
        assertEquals(3, store.load().getRadius());
        assertEquals(100, first.getRadius());
        assertEquals(updated, read(path));
        assertTrue(backups(path).isEmpty());
    }

    @Test
    void upgrades116ConfigurationWithoutChangingAliasesUnicodeOrUnknownSettings() throws IOException {
        Path path = directory.resolve("simplechat.json");
        // The original 1.16 configuration did not yet include world chat, nearby or FTB options.
        String legacy = "{\"enable_chat_mod\":true,\"enable_global_chat\":false,"
                + "\"enable_chat_colors\":false,\"local_chat_format\":\"☃ %player% > &7%message%\","
                + "\"global_chat_format\":\"&8[&bG&8] &r%player% > &e%message%\",\"chat_range\":32,"
                + "\"future\":{\"key\":null,\"values\":[1,2]}}";
        write(path, legacy);
        ConfigStore store = new ConfigStore(path);
        ChatConfig config = store.load();
        assertFalse(config.isGlobalChatEnabled());
        assertFalse(config.isWorldChatEnabled());
        assertFalse(config.getNoPlayerNearbyText().isEmpty());
        assertEquals(32, config.getRadius());
        assertEquals("☃ %player% > &7%message%", config.getLocalChatFormat());
        assertEquals("&8[&bG&8] &r%player% > &e%message%", config.getGlobalChatFormat());
        assertEquals(1, backups(path).size());
        assertEquals(legacy, read(backups(path).get(0)));
        String migrated = read(path);
        assertFalse(migrated.contains("enable_chat_colors"));
        JsonObject data = new Gson().fromJson(migrated, JsonObject.class);
        assertTrue(data.get("future").getAsJsonObject().get("key").isJsonNull());
        assertEquals(2, data.get("future").getAsJsonObject().get("values").getAsJsonArray().size());
        assertFalse(data.get("enable_world_chat").getAsBoolean());
        store.load();
        assertEquals(migrated, read(path));
        assertEquals(1, backups(path).size());
    }

    @Test
    void migratesDisabledNearbyNoticeToEmptyTextAndPreservesOriginalBackup() throws IOException {
        Path path = directory.resolve("simplechat.json");
        String old = "{\"no_players_nearby_message\":false,\"no_players_nearby_action_bar\":true,"
                + "\"no_players_nearby_text\":\"Никого нет\"}";
        write(path, old);
        ChatConfig config = new ConfigStore(path).load();
        assertEquals("", config.getNoPlayerNearbyText());
        assertFalse(read(path).contains("no_players_nearby_message"));
        assertFalse(read(path).contains("no_players_nearby_action_bar"));
        assertEquals(old, read(backups(path).get(0)));
    }

    @Test
    void upgradesOnlyKnownTemplatesAndImportsClickSuggestionOnce() throws IOException {
        Path path = directory.resolve("simplechat.json");
        String old = "{\"local_chat_format\":\"%ftbteam%%lp_prefix%%player%%lp_suffix% %message%\","
                + "\"world_chat_format\":\"%lp_group%\","
                + "\"no_players_nearby_text\":\"%lp_prefix% Никого нет\","
                + "\"suggests_when_you_click_on_the_player_name\":\"/tell %player% \","
                + "\"custom\":\"%lp_prefix%\"}";
        write(path, old);
        ConfigStore store = new ConfigStore(path);
        ChatConfig config = store.load();
        assertEquals("%ftbteams:team%%luckperms:prefix%%player%%luckperms:suffix% %message%", config.getLocalChatFormat());
        assertEquals("%luckperms:primary_group_name%", config.getWorldChatFormat());
        assertEquals("%luckperms:prefix% Никого нет", config.getNoPlayerNearbyText());
        assertEquals("/tell %player% ", config.getNicknameClickAction());
        String migrated = read(path);
        assertFalse(migrated.contains("suggests_when_you_click_on_the_player_name"));
        assertEquals("%lp_prefix%", new Gson().fromJson(migrated, JsonObject.class).get("custom").getAsString());
        store.load();
        assertEquals(migrated, read(path));
        assertEquals(1, backups(path).size());
        assertEquals(old, read(backups(path).get(0)));
    }

    @Test
    void explicitClickSettingTakesPriorityAndCanBeEmpty() throws IOException {
        Path path = directory.resolve("simplechat.json");
        write(path, "{\"nickname_click_action\":\"\",\"suggests_when_you_click_on_the_player_name\":\"/tell %player% \"}");
        assertEquals("", new ConfigStore(path).load().getNicknameClickAction());
    }

    @Test
    void malformedOrInvalidDataCannotOverwriteLastGoodConfigOrOriginalFile() throws IOException {
        Path path = directory.resolve("simplechat.json");
        ConfigStore store = new ConfigStore(path);
        write(path, "{\"chat_range\":5}");
        ChatConfig good = store.load();
        for (String invalid : new String[] {
                "", "null", "[]", "{", "{'chat_range':5}", "{unquoted:1}", "{} {}",
                "{\"chat_range\":null}", "{\"chat_range\":\"4\"}", "{\"chat_range\":-1}",
                "{\"chat_range\":2.1}", "{\"chat_range\":2147483648}", "{\"chat_range\":1e400}",
                "{\"chat_range\":3,\"chat_range\":4}", "{\"enable_global_chat\":\"true\"}",
                "{\"enable_local_chat\":\"true\"}", "{\"default_chat\":\"all\"}", "{\"default_chat\":null}",
                "{\"nickname_click_action\":false}", "{\"no_players_nearby_message\":\"false\"}",
                "{\"local_chat_format\":[]}", "{\"world_chat_format\":null}"}) {
            write(path, invalid);
            assertThrows(IOException.class, store::load, invalid);
            assertSame(good, store.current());
            assertEquals(5, store.current().getRadius());
            assertEquals(invalid, read(path));
        }
        assertEquals(1, backups(path).size());
        write(path, "{\"chat_range\":0}");
        assertEquals(0, store.load().getRadius());
        assertEquals(2, backups(path).size());
    }

    @Test
    void firstStartupWithCorruptFileKeepsTheFileAndInMemoryDefaults() throws IOException {
        Path path = directory.resolve("simplechat.json");
        ConfigStore store = new ConfigStore(path);
        write(path, "not json");
        assertThrows(IOException.class, store::load);
        assertEquals("not json", read(path));
        assertTrue(backups(path).isEmpty());
        assertEquals(100, store.current().getRadius());
    }

    private static List<Path> backups(Path path) throws IOException {
        try (Stream<Path> stream = Files.list(path.getParent())) {
            return stream.filter(file -> file.getFileName().toString().endsWith(".bak")).collect(Collectors.toList());
        }
    }

    private static String read(Path path) throws IOException {
        return new String(Files.readAllBytes(path), StandardCharsets.UTF_8);
    }

    private static void write(Path path, String json) throws IOException {
        Files.write(path, json.getBytes(StandardCharsets.UTF_8));
    }
}
