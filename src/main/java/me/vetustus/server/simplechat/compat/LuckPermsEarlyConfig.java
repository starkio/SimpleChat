package me.vetustus.server.simplechat.compat;

//? >=1.21.5 && <1.21.6 && luckperms {
/*import me.vetustus.server.simplechat.platform.Entrypoint;
import me.vetustus.server.simplechat.platform.Platform;

import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CountDownLatch;

// LuckPerms 5.5.0 consults its command settings during listener registration,
// before enable() constructs the configuration. Use its own adapters and order,
// including environment and system overrides. Never force commands on or off.
public final class LuckPermsEarlyConfig {
    private LuckPermsEarlyConfig() {}

    public static void prepare(Object instance, boolean fml) throws ReflectiveOperationException {
        Platform platform = new Entrypoint();
        if (!"5.5.0".equals(platform.versionOf("luckperms"))) return;
        if (!fml) {
            configure(instance);
            return;
        }
        // FML loads the plugin in a child classloader outside Mixin. The bootstrap
        // signals loadLatch after loading Configurate, just before registering its
        // listeners. Preserve both existing waiters and the original signal.
        Object bootstrap = pluginOf(instance);
        Field latch = bootstrap.getClass().getDeclaredField("loadLatch");
        latch.setAccessible(true);
        CountDownLatch original = (CountDownLatch) latch.get(bootstrap);
        latch.set(bootstrap, new CountDownLatch(1) {
            @Override public void countDown() {
                try {
                    latch.set(bootstrap, original);
                    configure(pluginOf(bootstrap));
                } catch (ReflectiveOperationException e) {
                    throw new IllegalStateException("Cannot initialize LuckPerms 5.5.0 configuration", e);
                } finally {
                    original.countDown();
                    super.countDown();
                }
            }
        });
    }

    private static void configure(Object plugin) throws ReflectiveOperationException {
        ClassLoader loader = plugin.getClass().getClassLoader();
        String root = "me.lucko.luckperms.common.";
        Class<?> api = loader.loadClass(root + "plugin.LuckPermsPlugin");
        Class<?> base = loader.loadClass(root + "plugin.AbstractLuckPermsPlugin");
        Field config = base.getDeclaredField("configuration");
        config.setAccessible(true);
        if (config.get(plugin) != null) return;

        String adapters = root + "config.generic.adapter.";
        List<Object> sources = new ArrayList<>();
        for (String type : List.of("FileSecretConfigAdapter", "SystemPropertyConfigAdapter",
                "EnvironmentVariableConfigAdapter")) {
            sources.add(loader.loadClass(adapters + type).getConstructor(api).newInstance(plugin));
        }
        Method file = base.getDeclaredMethod("provideConfigurationAdapter");
        file.setAccessible(true);
        sources.add(file.invoke(plugin));
        Object settings = loader.loadClass(adapters + "MultiConfigurationAdapter")
                .getConstructor(api, List.class).newInstance(plugin, sources);
        config.set(plugin, config.getType().getConstructor(api, file.getReturnType())
                .newInstance(plugin, settings));
    }

    private static Object pluginOf(Object object) throws ReflectiveOperationException {
        Field field = object.getClass().getDeclaredField("plugin");
        field.setAccessible(true);
        return field.get(object);
    }
}
*///?}
