package me.vetustus.server.simplechat.integration;

import me.vetustus.server.simplechat.api.Placeholders;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;

import java.util.HashMap;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.function.Function;
import java.util.function.Predicate;
import java.util.logging.Level;
import java.util.logging.Logger;

/** Optional APIs are resolved only if their mod is loaded and the template uses the key. */
public final class Integrations {
    private static final Logger LOG = Logger.getLogger("SimpleChat");
    private final Set<String> warned = ConcurrentHashMap.newKeySet();
    private final Predicate<String> loaded;
    private final Provider provider;

    interface Provider {
        Component resolve(String key, ServerPlayer player) throws ReflectiveOperationException;
    }

    public Integrations(Predicate<String> modLoaded) {
        this(modLoaded, Integrations::external);
    }

    Integrations(Predicate<String> modLoaded, Provider provider) {
        this.loaded = modLoaded;
        this.provider = provider;
    }

    public Function<String, String> placeholders(ServerPlayer player, UUID uuid, String name) {
        return lookup(player, uuid, name);
    }

    public Lookup lookup(ServerPlayer player, UUID uuid, String name) {
        return new Lookup(player, uuid, name);
    }

    /** A single snapshot for the template, nickname action and all recipients of one message. */
    public final class Lookup implements Function<String, String> {
        private final ServerPlayer player;
        private final UUID uuid;
        private final Map<String, String> values = new HashMap<>();
        private final Map<String, Component> components = new HashMap<>();

        private Lookup(ServerPlayer player, UUID uuid, String name) {
            this.player = player;
            this.uuid = uuid;
            values.put("player", name);
        }

        @Override
        public String apply(String key) {
            key = canonical(key);
            if (!values.containsKey(key)) values.put(key, resolve(key));
            return values.get(key);
        }

        /** Only populated for tokens already resolved through PB4. Never looks up player input. */
        public Component component(String key) {
            return components.get(canonical(key));
        }

        private String resolve(String key) {
            boolean failed = false;
            try {
                String value = Placeholders.resolve(key, player);
                if (value != null) return value;
                if (key.indexOf(':') > 0 && loaded.test("placeholder-api")) {
                    Component parsed = provider.resolve(key, player);
                    if (parsed != null) {
                        String text = parsed.getString();
                        // Plain LuckPerms metadata can contain legacy codes, including hex.
                        if (!isLegacyMetadata(key, text)) {
                            components.put(key, parsed);
                        }
                        return text;
                    }
                }
            } catch (ReflectiveOperationException | RuntimeException | LinkageError ex) {
                warn(key, ex);
                failed = true;
            }
            if ("player:name".equals(key)) return values.get("player");
            String value = builtin(key, uuid);
            return failed && value == null ? "" : value;
        }
    }

    private static boolean isLegacyMetadata(String key, String text) {
        return ("luckperms:prefix".equals(key) || "luckperms:suffix".equals(key)
                || "luckperms:primary_group_name".equals(key))
                && (text.indexOf('&') >= 0 || text.indexOf('\u00a7') >= 0);
    }

    private static String canonical(String key) {
        switch (key) {
            case "ftbteam": return "ftbteams:team";
            case "lp_group": return "luckperms:primary_group_name";
            case "lp_prefix": return "luckperms:prefix";
            case "lp_suffix": return "luckperms:suffix";
            default: return key;
        }
    }

    private String builtin(String key, UUID uuid) {
        try {
            switch (key) {
                case "ftbteams:team":
                    //? ftbteams {
                    return loaded.test("ftbteams") ? FTBTeamsIntegration.getTeam(uuid) : "";
                    //?} else {
                    /*return "";
                    *///?}
                case "luckperms:primary_group_name":
                case "luckperms:prefix":
                case "luckperms:suffix":
                    //? luckperms {
                    if (!loaded.test("luckperms")) return "";
                    String field = "luckperms:primary_group_name".equals(key) ? "lp_group"
                            : "luckperms:prefix".equals(key) ? "lp_prefix" : "lp_suffix";
                    return LuckPermsIntegration.resolve(uuid, field);
                    //?} else {
                    /*return "";
                    *///?}
                default:
                    return null;
            }
        } catch (Exception | LinkageError ex) {
            warn(key, ex);
            return "";
        }
    }

    private void warn(String key, Throwable error) {
        int separator = key.indexOf(' ');
        String name = separator < 0 ? key : key.substring(0, separator);
        if (warned.add(name)) LOG.log(Level.WARNING, "SimpleChat placeholder unavailable: " + name, error);
    }

    private static Component external(String key, ServerPlayer player) throws ReflectiveOperationException {
        //? placeholder {
        return PlaceholderIntegration.resolve(key, player);
        //?} else {
        /*return null;
        *///?}
    }
}
