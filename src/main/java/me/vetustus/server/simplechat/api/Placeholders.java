package me.vetustus.server.simplechat.api;

import net.minecraft.server.level.ServerPlayer;

import java.util.Arrays;
import java.util.List;
import java.util.Objects;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ConcurrentMap;
import java.util.function.Function;
import java.util.regex.Pattern;

/** Additional template substitutions. Player input never reaches these handlers. */
public final class Placeholders {
    private static final ConcurrentMap<String, Function<ServerPlayer, String>> RESOLVERS = new ConcurrentHashMap<>();
    private static final Pattern NAME = Pattern.compile("[a-z0-9_./-]+(?::[a-z0-9_./-]+)?");
    private static final List<String> RESERVED = Arrays.asList(
            "player", "player:name", "message", "ftbteam", "lp_group", "lp_prefix", "lp_suffix",
            "ftbteams:team", "luckperms:primary_group_name", "luckperms:prefix", "luckperms:suffix");

    private Placeholders() {}

    /** Register a bare key, without percent signs. Run the returned action to unregister it. */
    public static Runnable register(String key, Function<ServerPlayer, String> resolver) {
        Objects.requireNonNull(resolver);
        if (!NAME.matcher(key).matches() || RESERVED.contains(key)) {
            throw new IllegalArgumentException("Invalid or reserved SimpleChat placeholder: " + key);
        }
        if (RESOLVERS.putIfAbsent(key, resolver) != null) {
            throw new IllegalArgumentException("Duplicate SimpleChat placeholder: " + key);
        }
        return () -> RESOLVERS.remove(key, resolver);
    }

    /** Returns null for an unknown key, the empty string for a resolver returning null. */
    public static String resolve(String key, ServerPlayer player) {
        Function<ServerPlayer, String> resolver = RESOLVERS.get(key);
        return resolver == null ? null : Objects.toString(resolver.apply(player), "");
    }
}
