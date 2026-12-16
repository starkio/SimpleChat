package me.vetustus.server.simplechat.compat;

//? (fabric || quilt) && ftbteams && >=1.20.5 && <1.20.6 {
/*import org.objectweb.asm.tree.ClassNode;
import org.spongepowered.asm.mixin.extensibility.IMixinConfigPlugin;
import org.spongepowered.asm.mixin.extensibility.IMixinInfo;

import java.util.List;
import java.util.Set;

public final class Ftb1205Plugin implements IMixinConfigPlugin {
    @Override public boolean shouldApplyMixin(String target, String mixin) {
        if (!mixin.startsWith("me.vetustus.server.simplechat.mixin.Ftb1205")) return true;
        return "2004.1.2".equals(version("ftbteams")) && "2004.2.2".equals(version("ftblibrary"))
                && "12.0.29".equals(version("architectury"));
    }

    private static String version(String id) {
*///?}
        //? fabric && ftbteams && >=1.20.5 && <1.20.6 {
        /*return net.fabricmc.loader.api.FabricLoader.getInstance().getModContainer(id)
                .map(mod -> mod.getMetadata().getVersion().getFriendlyString()).orElse(null);
        *///?} quilt && ftbteams && >=1.20.5 && <1.20.6 {
        /*return org.quiltmc.loader.api.QuiltLoader.getModContainer(id)
                .map(mod -> mod.metadata().version().raw()).orElse(null);
        *///?}
//? (fabric || quilt) && ftbteams && >=1.20.5 && <1.20.6 {
    /*}

    @Override public void onLoad(String mixinPackage) {}
    @Override public String getRefMapperConfig() { return null; }
    @Override public void acceptTargets(Set<String> targets, Set<String> others) {}
    @Override public List<String> getMixins() { return null; }
    @Override public void preApply(String name, ClassNode node, String mixin, IMixinInfo info) {}
    @Override public void postApply(String name, ClassNode node, String mixin, IMixinInfo info) {}
}
*///?}
