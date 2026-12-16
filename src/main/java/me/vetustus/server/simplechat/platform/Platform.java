package me.vetustus.server.simplechat.platform;

import java.nio.file.Path;

/** The only platform services that chat needs. Command registration is common to all loaders. */
public interface Platform {
    Path configDirectory();
    boolean isLoaded(String modId);
    String versionOf(String modId) throws ReflectiveOperationException;

    // FML's IModInfo and ArtifactVersion have moved between loader generations.
    static String containerVersion(Object container) throws ReflectiveOperationException {
        if (container == null) return null;
        java.lang.reflect.Method info = container.getClass().getMethod("getModInfo");
        Object version = info.getReturnType().getMethod("getVersion").invoke(info.invoke(container));
        return version == null ? null : version.toString();
    }
}
