package me.vetustus.server.simplechat.integration;

import java.lang.reflect.Method;
import java.util.Objects;
import java.util.UUID;

/** Reads the online user's existing cache, never waits for storage or starts a lookup task. */
final class LuckPermsIntegration {
    private LuckPermsIntegration() {}

    private static Method userLookup() throws ReflectiveOperationException {
        return Class.forName("net.luckperms.api.model.user.UserManager").getMethod("getUser", UUID.class);
    }

    private static Object user(Method getUser, UUID uuid) throws ReflectiveOperationException {
        // Use the public API return types. LuckPerms implementation classes can be non-public.
        Method api = Class.forName("net.luckperms.api.LuckPermsProvider").getMethod("get");
        Method users = api.getReturnType().getMethod("getUserManager");
        return getUser.invoke(users.invoke(api.invoke(null)), uuid);
    }

    static boolean permitted(UUID uuid, String node, boolean fallback) throws ReflectiveOperationException {
        Method getUser = userLookup();
        Object user = user(getUser, uuid);
        if (user == null) return fallback;
        Method cache = getUser.getReturnType().getMethod("getCachedData");
        Method permissions = cache.getReturnType().getMethod("getPermissionData");
        Object data = permissions.invoke(cache.invoke(user));
        Object result = permissions.getReturnType().getMethod("checkPermission", String.class).invoke(data, node);
        // FALSE is a denial even for operators. Only UNDEFINED inherits vanilla defaults.
        String decision = ((Enum<?>) result).name();
        return "UNDEFINED".equals(decision) ? fallback : "TRUE".equals(decision);
    }

    static String resolve(UUID uuid, String key) throws ReflectiveOperationException {
        Method getUser = userLookup();
        Object user = user(getUser, uuid);
        if (user == null) return "";
        if ("lp_group".equals(key)) {
            return Objects.toString(getUser.getReturnType().getMethod("getPrimaryGroup").invoke(user), "");
        }
        Method cache = getUser.getReturnType().getMethod("getCachedData");
        Method meta = cache.getReturnType().getMethod("getMetaData");
        String method = "lp_prefix".equals(key) ? "getPrefix" : "getSuffix";
        Object value = meta.getReturnType().getMethod(method).invoke(meta.invoke(cache.invoke(user)));
        return Objects.toString(value, "");
    }
}
