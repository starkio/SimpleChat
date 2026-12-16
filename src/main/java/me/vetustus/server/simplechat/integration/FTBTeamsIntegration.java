package me.vetustus.server.simplechat.integration;

import net.minecraft.network.chat.Component;

import java.lang.reflect.Method;
import java.util.Optional;
import java.util.UUID;

/** FTB Teams changed both its API package and team lookup in 2001. */
final class FTBTeamsIntegration {
    private FTBTeamsIntegration() {}

    static String getTeam(UUID uuid) throws ReflectiveOperationException {
        Method api;
        try {
            api = Class.forName("dev.ftb.mods.ftbteams.api.FTBTeamsAPI").getMethod("api");
        } catch (ClassNotFoundException | NoSuchMethodException ex) {
            return legacy(uuid);
        }
        Object service = api.invoke(null);
        if (service == null) return "";
        Method manager = api.getReturnType().getMethod("getManager");
        Object teams = manager.invoke(service);
        if (teams == null) return "";
        Object result = manager.getReturnType().getMethod("getTeamForPlayerID", UUID.class).invoke(teams, uuid);
        Object team = result instanceof Optional ? ((Optional<?>) result).orElse(null) : result;
        if (team == null) return "";
        Class<?> type = Class.forName("dev.ftb.mods.ftbteams.api.Team");
        if (Boolean.TRUE.equals(type.getMethod("isPlayerTeam").invoke(team))) return "";
        return name(type.getMethod("getName").invoke(team));
    }

    private static String legacy(UUID uuid) throws ReflectiveOperationException {
        Class<?> api = Class.forName("dev.ftb.mods.ftbteams.FTBTeamsAPI");
        Object team = api.getMethod("getPlayerTeam", UUID.class).invoke(null, uuid);
        if (team == null) return "";
        Object type = team.getClass().getMethod("getType").invoke(team);
        if (Boolean.TRUE.equals(type.getClass().getMethod("isPlayer").invoke(type))) return "";
        return name(team.getClass().getMethod("getDisplayName").invoke(team));
    }

    private static String name(Object value) {
        if (value instanceof Component) return ((Component) value).getString();
        return value instanceof String ? (String) value : "";
    }
}
