package me.vetustus.server.simplechat.integration;

import com.google.gson.Gson;
import me.vetustus.server.simplechat.platform.Platform;
import net.minecraft.server.level.ServerPlayer;

import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.function.Predicate;
import java.util.logging.Level;
import java.util.logging.Logger;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** A runtime floor belongs to the game and loader that produced this JAR. */
public final class IntegrationSupport implements Predicate<String> {
    private static final Logger LOG = Logger.getLogger("SimpleChat");
    private static final Pattern VERSION = Pattern.compile("^[vV]?(\\d+(?:\\.\\d+)+)(?:-build[.-](\\d+))?");
    private final Platform platform;
    private final Map<String, String> minimum;
    private final Map<String, Boolean> available = new ConcurrentHashMap<>();
    private boolean warnedPermissions;
    //? vanish {
    private final VanishIntegration vanish;
    //?}

    public IntegrationSupport(Platform platform) {
        this(platform, readFloors());
    }

    IntegrationSupport(Platform platform, Map<String, String> minimum) {
        this.platform = platform;
        this.minimum = minimum;
        //? vanish {
        vanish = new VanishIntegration(platform::isLoaded);
        //?}
    }

    public interface Visibility {
        Visibility PUBLIC = new Visibility() {};
        default boolean canChat() { return true; }
        default boolean hidden() { return false; }
        default boolean canSee(ServerPlayer viewer) { return true; }
        default boolean visibleToSender(ServerPlayer viewer) { return true; }
    }

    public Visibility visibility(ServerPlayer sender) {
        //? vanish {
        return vanish.session(sender);
        //?} else {
        /*return Visibility.PUBLIC;
        *///?}
    }

    public boolean permitted(ServerPlayer player, String node, boolean fallback) {
        //? luckperms {
        try {
            if (test("luckperms")) return LuckPermsIntegration.permitted(player.getUUID(), node, fallback);
        } catch (ReflectiveOperationException | RuntimeException | LinkageError ex) {
            if (!warnedPermissions) {
                warnedPermissions = true;
                LOG.log(Level.WARNING, "Cannot check LuckPerms permissions. Using server defaults.", ex);
            }
        }
        //?}
        return fallback;
    }

    private static Map<String, String> readFloors() {
        try (InputStream stream = IntegrationSupport.class.getResourceAsStream("/simplechat.integrations.json")) {
            if (stream == null) throw new IOException("Missing simplechat.integrations.json");
            try (Reader reader = new InputStreamReader(stream, StandardCharsets.UTF_8)) {
                Map<String, String> result = new LinkedHashMap<>();
                new Gson().fromJson(reader, com.google.gson.JsonObject.class).entrySet()
                        .forEach(e -> result.put(e.getKey(), e.getValue().getAsString()));
                return result;
            }
        } catch (IOException | RuntimeException ex) {
            LOG.log(Level.WARNING, "Unable to load optional integration versions", ex);
            return Collections.emptyMap();
        }
    }

    @Override
    public boolean test(String id) {
        return available.computeIfAbsent(id, this::check);
    }

    private boolean check(String id) {
        if (!platform.isLoaded(id)) return false;
        String floor = minimum.get("placeholder-api".equals(id) ? "placeholder" : id);
        if (floor == null) return false;
        try {
            String version = platform.versionOf(id);
            if (atLeast(version, floor)) return true;
            LOG.warning("Disabled optional " + id + " integration. Installed " + version + ", need " + floor);
        } catch (ReflectiveOperationException | RuntimeException | LinkageError ex) {
            LOG.log(Level.WARNING, "Cannot identify optional mod " + id, ex);
        }
        return false;
    }

    // Published names include v5.4.102-fabric and 1802.2.10-build.65.
    // Compare numeric components instead of lexicographic string order.
    static boolean atLeast(String installed, String required) {
        int[] left = parts(installed);
        int[] right = parts(required);
        if (left == null || right == null) return false;
        for (int i = 0; i < Math.max(left.length, right.length); i++) {
            int a = i < left.length ? left[i] : 0;
            int b = i < right.length ? right[i] : 0;
            if (a != b) return a > b;
        }
        return true;
    }

    private static int[] parts(String version) {
        if (version == null) return null;
        Matcher matcher = VERSION.matcher(version);
        if (!matcher.find()) return null;
        String raw = matcher.group(1) + (matcher.group(2) == null ? "" : "." + matcher.group(2));
        return Arrays.stream(raw.split("\\.")).mapToInt(Integer::parseInt).toArray();
    }
}
