package me.vetustus.server.simplechat.compat;

//? (fabric || quilt || neoforge) && ftbteams && >=26.3 && <26.4 {
/*import org.objectweb.asm.tree.ClassNode;
import org.spongepowered.asm.mixin.extensibility.IMixinConfigPlugin;
import org.spongepowered.asm.mixin.extensibility.IMixinInfo;

import java.util.List;
import java.util.Set;

public final class Ftb263Plugin implements IMixinConfigPlugin {
    @Override public boolean shouldApplyMixin(String target, String mixin) {
        if (!mixin.startsWith("me.vetustus.server.simplechat.mixin.Ftb263")) return true;
        return "26.1.2.5".equals(version("ftbteams")) && "26.1.2.7".equals(version("ftblibrary"));
    }

    private static String version(String id) {
*///?}
        //? fabric && ftbteams && >=26.3 && <26.4 {
        /*return net.fabricmc.loader.api.FabricLoader.getInstance().getModContainer(id)
                .map(mod -> mod.getMetadata().getVersion().getFriendlyString()).orElse(null);
        *///?} quilt && ftbteams && >=26.3 && <26.4 {
        /*return org.quiltmc.loader.api.QuiltLoader.getModContainer(id)
                .map(mod -> mod.metadata().version().raw()).orElse(null);
        *///?} neoforge && ftbteams && >=26.3 && <26.4 {
        /*return net.neoforged.fml.loading.FMLLoader.getCurrent().getLoadingModList().getMods().stream()
                .filter(mod -> id.equals(mod.getModId())).findFirst()
                .map(mod -> mod.getVersion().toString()).orElse(null);
        *///?}
//? (fabric || quilt || neoforge) && ftbteams && >=26.3 && <26.4 {
    /*}

    @Override public void onLoad(String mixinPackage) {}
    @Override public String getRefMapperConfig() { return null; }
    @Override public void acceptTargets(Set<String> targets, Set<String> others) {}
    @Override public List<String> getMixins() { return null; }
    @Override public void preApply(String name, ClassNode node, String mixin, IMixinInfo info) {}
    @Override public void postApply(String name, ClassNode node, String mixin, IMixinInfo info) {}
}
*///?}
