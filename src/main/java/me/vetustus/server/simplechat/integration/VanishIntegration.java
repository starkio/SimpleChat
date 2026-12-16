package me.vetustus.server.simplechat.integration;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;

import java.lang.reflect.Method;
import java.lang.reflect.Modifier;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.function.Predicate;
import java.util.logging.Level;
import java.util.logging.Logger;

/** Drex Vanish is optional. Only cache method handles, never player state or reloadable settings. */
public final class VanishIntegration {
    private static final AtomicBoolean WARNED = new AtomicBoolean();
    private static final Session ABSENT = new Session(null, null, false, true);
    private static final Session BLOCKED = new Session(null, null, true, false);
    private final Predicate<String> loaded;
    private Method isVanished;
    private Method canSee;

    public VanishIntegration(Predicate<String> modLoaded) {
        loaded = modLoaded;
    }

    /** Called once per message on the server thread. */
    public Session session(ServerPlayer sender) {
        try {
            if (!loaded.test("melius-vanish") && !loaded.test("vanish")) return ABSENT;
            if (isVanished == null) {
                Class<?> api = Class.forName("me.drex.vanish.api.VanishAPI");
                canSee = api.getMethod("canSeePlayer", ServerPlayer.class, ServerPlayer.class);
                isVanished = api.getMethod("isVanished", Entity.class);
            }
            boolean hidden = (boolean) isVanished.invoke(null, sender);
            if (hidden && chatDisabled()) return BLOCKED;
            return new Session(sender, canSee, hidden, true);
        } catch (ReflectiveOperationException | RuntimeException | LinkageError ex) {
            warn(ex);
            return BLOCKED;
        }
    }

    private static boolean chatDisabled() throws ReflectiveOperationException {
        Method config = Class.forName("me.drex.vanish.config.ConfigManager").getMethod("vanish");
        Object manager = Modifier.isStatic(config.getModifiers()) ? null
                : config.getDeclaringClass().getField("INSTANCE").get(null);
        try {
            return config.getReturnType().getField("disableChat").getBoolean(config.invoke(manager));
        } catch (NoSuchFieldException legacy) {
            // Vanish 1.0.x and its 1.18.2 backport have no explicit opt-in to chat while hidden.
            if (manager != null) return true;
            throw legacy;
        }
    }

    private static void warn(Throwable error) {
        if (WARNED.compareAndSet(false, true)) {
            Logger.getLogger("SimpleChat").log(Level.WARNING,
                    "Cannot verify Vanish visibility. Blocking unverified chat delivery.", error);
        }
    }

    public static final class Session implements IntegrationSupport.Visibility {
        private final ServerPlayer sender;
        private final Method visibility;
        private final boolean hidden;
        private final boolean allowed;

        private Session(ServerPlayer sender, Method visibility, boolean hidden, boolean allowed) {
            this.sender = sender;
            this.visibility = visibility;
            this.hidden = hidden;
            this.allowed = allowed;
        }

        public boolean canChat() { return allowed; }
        public boolean hidden() { return hidden; }
        public boolean canSee(ServerPlayer viewer) { return visible(sender, viewer); }
        public boolean visibleToSender(ServerPlayer viewer) { return visible(viewer, sender); }

        private boolean visible(ServerPlayer actor, ServerPlayer observer) {
            if (visibility == null) return allowed;
            try {
                return (boolean) visibility.invoke(null, actor, observer);
            } catch (ReflectiveOperationException | RuntimeException | LinkageError ex) {
                warn(ex);
                return false;
            }
        }
    }
}
