package me.vetustus.server.simplechat.compat;

//? (fabric || quilt) && ftbteams && >=1.20.5 && <1.20.6 {
/*import net.minecraft.core.HolderLookup;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;

import java.lang.reflect.Method;

public final class Ftb1205Compatibility {
    private static final Method MESSAGE_TYPE = method("dev.architectury.networking.simple.Message", "getType");
    private static final Method MESSAGE_ID = method("dev.architectury.networking.simple.MessageType", "getId");
    private static final Method CAN_RECEIVE = method("dev.architectury.networking.NetworkManager", "canPlayerReceive",
            ServerPlayer.class, ResourceLocation.class);
    private static final Method TEAMS_API = method("dev.ftb.mods.ftbteams.api.FTBTeamsAPI", "api");
    private static final Method TEAM_MANAGER = method("dev.ftb.mods.ftbteams.api.FTBTeamsAPI$API", "getManager");
    private static final Method SERVER = method("dev.ftb.mods.ftbteams.api.TeamManager", "getServer");

    private Ftb1205Compatibility() {}

    public static ResourceLocation ftbChannel(Object message) {
        String type = message.getClass().getName();
        if (!type.startsWith("dev.ftb.mods.ftbteams.") && !type.startsWith("dev.ftb.mods.ftblibrary.")) return null;
        ResourceLocation id = (ResourceLocation) invoke(MESSAGE_ID, invoke(MESSAGE_TYPE, message));
        return "ftbteams".equals(id.getNamespace()) || "ftblibrary".equals(id.getNamespace()) ? id : null;
    }

    public static boolean canReceive(ServerPlayer player, ResourceLocation channel) {
        return (boolean) invoke(CAN_RECEIVE, null, player, channel);
    }

    public static HolderLookup.Provider teamRegistries() {
        Object manager = invoke(TEAM_MANAGER, invoke(TEAMS_API, null));
        MinecraftServer server = (MinecraftServer) invoke(SERVER, manager);
        return server.registryAccess();
    }

    private static Method method(String type, String name, Class<?>... parameters) {
        try {
            return Class.forName(type, false, Ftb1205Compatibility.class.getClassLoader())
                    .getMethod(name, parameters);
        } catch (ReflectiveOperationException ex) {
            throw new IllegalStateException("Missing FTB Teams 1.20.5 compatibility method " + type + "." + name, ex);
        }
    }

    private static Object invoke(Method method, Object target, Object... args) {
        try {
            return method.invoke(target, args);
        } catch (ReflectiveOperationException ex) {
            throw new IllegalStateException("Could not call " + method, ex);
        }
    }
}
*///?}
