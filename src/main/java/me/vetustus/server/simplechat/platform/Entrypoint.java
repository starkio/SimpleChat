package me.vetustus.server.simplechat.platform;

import java.nio.file.Path;

//? fabric {
import net.fabricmc.api.ModInitializer;
import net.fabricmc.loader.api.FabricLoader;

public final class Entrypoint implements Platform, ModInitializer {
    public void onInitialize() {
        me.vetustus.server.simplechat.SimpleChat.initialize(this);
    }
    public Path configDirectory() { return FabricLoader.getInstance().getConfigDir(); }
    public boolean isLoaded(String id) { return FabricLoader.getInstance().isModLoaded(id); }
    public String versionOf(String id) {
        return FabricLoader.getInstance().getModContainer(id)
                .map(mod -> mod.getMetadata().getVersion().getFriendlyString()).orElse(null);
    }
}
//?} quilt {
/*import org.quiltmc.loader.api.QuiltLoader;

// Quilt's native metadata loads the common mixins without QSL.
public final class Entrypoint implements Platform {
    public Path configDirectory() { return QuiltLoader.getConfigDir(); }
    public boolean isLoaded(String id) { return QuiltLoader.isModLoaded(id); }
    public String versionOf(String id) {
        return QuiltLoader.getModContainer(id).map(mod -> mod.metadata().version().raw()).orElse(null);
    }
}
*///?} neoforge && >=1.20.2 {
/*import net.neoforged.fml.common.Mod;
import net.neoforged.fml.ModList;
import net.neoforged.fml.loading.FMLPaths;

@Mod("simplechat")
public final class Entrypoint implements Platform {
    public Path configDirectory() { return FMLPaths.CONFIGDIR.get(); }
    public boolean isLoaded(String id) { return ModList.get().isLoaded(id); }
    public String versionOf(String id) throws ReflectiveOperationException {
        return Platform.containerVersion(ModList.get().getModContainerById(id).orElse(null));
    }
}
*///?} else {
/*import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.ModList;
import net.minecraftforge.fml.loading.FMLPaths;

@Mod("simplechat")
public final class Entrypoint implements Platform {
    public Path configDirectory() { return FMLPaths.CONFIGDIR.get(); }
    public boolean isLoaded(String id) { return ModList.get().isLoaded(id); }
    public String versionOf(String id) throws ReflectiveOperationException {
        return Platform.containerVersion(ModList.get().getModContainerById(id).orElse(null));
    }
}
*///?}
