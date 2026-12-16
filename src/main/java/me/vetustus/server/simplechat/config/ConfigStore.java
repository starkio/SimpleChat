package me.vetustus.server.simplechat.config;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonPrimitive;
import com.google.gson.stream.JsonReader;
import com.google.gson.stream.JsonToken;
import me.vetustus.server.simplechat.ChatConfig;

import java.io.IOException;
import java.io.Writer;
import java.nio.charset.StandardCharsets;
import java.nio.file.AtomicMoveNotSupportedException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.Map;
import java.util.Objects;

/** Only publish a new snapshot after the entire read, validation and possible migration succeed. */
public final class ConfigStore {
    private static final Gson JSON = new GsonBuilder()
            .disableHtmlEscaping().serializeNulls().setPrettyPrinting().create();
    private static final JsonObject DEFAULTS = JSON.toJsonTree(new ChatConfig()).getAsJsonObject();

    private final Path file;
    private volatile ChatConfig current = new ChatConfig();

    public ConfigStore(Path file) {
        this.file = Objects.requireNonNull(file).toAbsolutePath();
    }

    public ChatConfig current() {
        return current;
    }

    public synchronized ChatConfig load() throws IOException {
        boolean create = Files.notExists(file);
        Path target = create ? file : file.toRealPath();
        ChatConfig next;
        try {
            JsonObject data = create ? new JsonObject() : read(target);
            boolean migrate = migrateLegacyOptions(data);
            for (Map.Entry<String, JsonElement> entry : DEFAULTS.entrySet()) {
                String key = entry.getKey();
                if (!data.has(key)) {
                    data.add(key, entry.getValue());
                    migrate = true;
                } else {
                    JsonPrimitive sample = entry.getValue().getAsJsonPrimitive();
                    validate(key, data.get(key), sample);
                    if (sample.isString() && !key.equals("default_chat")) migrate |= migrateTemplate(data, key);
                }
            }
            next = JSON.fromJson(data, ChatConfig.class);
            String channel = next.getDefaultChat();
            if (!"local".equals(channel) && !"world".equals(channel) && !"global".equals(channel)) {
                throw new IOException("default_chat must be local, world or global");
            }
            if (migrate) {
                write(target, data, create);
            }
        } catch (IllegalStateException | IllegalArgumentException | com.google.gson.JsonParseException ex) {
            throw new IOException("Invalid SimpleChat configuration in " + file, ex);
        }
        current = next;
        return next;
    }

    private static boolean migrateLegacyOptions(JsonObject data) throws IOException {
        JsonElement colors = data.remove("enable_chat_colors");
        JsonElement actionBar = data.remove("no_players_nearby_action_bar");
        JsonElement nearby = data.remove("no_players_nearby_message");
        if (nearby != null) {
            validate("no_players_nearby_message", nearby, new JsonPrimitive(true));
            if (!nearby.getAsBoolean()) data.addProperty("no_players_nearby_text", "");
        }
        JsonElement suggest = data.remove("suggests_when_you_click_on_the_player_name");
        if (suggest != null && !data.has("nickname_click_action")) data.add("nickname_click_action", suggest);
        return colors != null || actionBar != null || nearby != null || suggest != null;
    }

    private static boolean migrateTemplate(JsonObject data, String key) {
        String template = data.get(key).getAsString();
        String updated = template.replace("%ftbteam%", "%ftbteams:team%")
                .replace("%lp_prefix%", "%luckperms:prefix%")
                .replace("%lp_suffix%", "%luckperms:suffix%")
                .replace("%lp_group%", "%luckperms:primary_group_name%");
        if (updated.equals(template)) return false;
        data.addProperty(key, updated);
        return true;
    }

    private static JsonObject read(Path path) throws IOException {
        // Gson.fromJson(Reader, ...) implicitly enables lenient mode on older versions.
        try (JsonReader reader = new JsonReader(Files.newBufferedReader(path, StandardCharsets.UTF_8))) {
            reader.beginObject();
            JsonObject data = new JsonObject();
            while (reader.hasNext()) {
                String key = reader.nextName();
                if (data.has(key)) {
                    throw new IOException("Duplicate SimpleChat option: " + key);
                }
                data.add(key, JSON.getAdapter(JsonElement.class).read(reader));
            }
            reader.endObject();
            if (reader.peek() != JsonToken.END_DOCUMENT) {
                throw new IOException("Trailing data in " + path);
            }
            return data;
        }
    }

    private static void validate(String key, JsonElement item, JsonPrimitive sample) throws IOException {
        if (item.isJsonPrimitive()) {
            JsonPrimitive value = item.getAsJsonPrimitive();
            if ((sample.isBoolean() && value.isBoolean()) || (sample.isString() && value.isString())) {
                return;
            }
            if (sample.isNumber() && value.isNumber()) {
                try {
                    if (value.getAsBigDecimal().intValueExact() >= 0) {
                        return;
                    }
                } catch (ArithmeticException | NumberFormatException ex) {
                    throw new IOException(key + " must be a non-negative 32-bit integer", ex);
                }
            }
        }
        throw new IOException("Invalid value for SimpleChat option: " + key);
    }

    private static void write(Path path, JsonObject data, boolean create) throws IOException {
        Path dir = path.getParent();
        Files.createDirectories(dir);
        String prefix = path.getFileName().toString() + ".";
        Path temp = Files.createTempFile(dir, prefix, ".tmp");
        try {
            try (Writer out = Files.newBufferedWriter(temp, StandardCharsets.UTF_8)) {
                JSON.toJson(data, out);
                out.write('\n');
            }
            if (create) {
                // Do not replace a file that appeared between the initial check and the move.
                Files.move(temp, path);
                return;
            }
            Path backup = Files.createTempFile(dir, prefix, ".bak");
            Files.copy(path, backup, StandardCopyOption.REPLACE_EXISTING);
            try {
                Files.move(temp, path, StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
            } catch (AtomicMoveNotSupportedException ex) {
                Files.move(temp, path, StandardCopyOption.REPLACE_EXISTING);
            }
        } finally {
            Files.deleteIfExists(temp);
        }
    }
}
