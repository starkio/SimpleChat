package me.vetustus.server.simplechat.compat;

//? (fabric || neoforge) && ftbteams && >=26.4 && <26.5 {
/*import org.objectweb.asm.tree.ClassNode;
import org.spongepowered.asm.mixin.extensibility.IMixinConfigPlugin;
import org.spongepowered.asm.mixin.extensibility.IMixinInfo;

import java.util.List;
import java.util.Set;

public final class Ftb264Plugin implements IMixinConfigPlugin {
    @Override public boolean shouldApplyMixin(String target, String mixin) {
        if (mixin.endsWith(".Neo264NetworkFiltersMixin")) {
            String neoForge = version("neoforge");
            return "26.4.0.33-beta".equals(neoForge) || "26.4.0.34-beta".equals(neoForge);
        }
        String prefix = "me.vetustus.server.simplechat.mixin.Ftb";
        if (!mixin.startsWith(prefix + "263") && !mixin.startsWith(prefix + "264")) return true;
        return "26.1.2.5".equals(version("ftbteams")) && "26.1.2.7".equals(version("ftblibrary"));
    }

    private static String version(String id) {
*///?}
        //? fabric && ftbteams && >=26.4 && <26.5 {
        /*return net.fabricmc.loader.api.FabricLoader.getInstance().getModContainer(id)
                .map(mod -> mod.getMetadata().getVersion().getFriendlyString()).orElse(null);
        *///?} neoforge && ftbteams && >=26.4 && <26.5 {
        /*return net.neoforged.fml.loading.FMLLoader.getCurrent().getLoadingModList().getMods().stream()
                .filter(mod -> id.equals(mod.getModId())).findFirst()
                .map(mod -> mod.getVersion().toString()).orElse(null);
        *///?}
//? (fabric || neoforge) && ftbteams && >=26.4 && <26.5 {
    /*}

    @Override public void onLoad(String mixinPackage) {}
    @Override public String getRefMapperConfig() { return null; }
    @Override public void acceptTargets(Set<String> targets, Set<String> others) {}
    @Override public List<String> getMixins() { return null; }
    @Override public void preApply(String name, ClassNode node, String mixin, IMixinInfo info) {
        if (mixin.endsWith(".Ftb264AbiMixin")) Ftb264Abi.rewrite(node);
*///?}
        //? fabric && ftbteams && >=26.4 && <26.5 {
        /*if (mixin.endsWith(".Ftb264FabricEntrypointMixin")) Ftb264FabricAbi.removeLegacyArguments(node);
        *///?} neoforge && ftbteams && >=26.4 && <26.5 {
        /*if (mixin.endsWith(".Ftb264NeoEntrypointMixin") || mixin.endsWith(".Ftb264NeoMiscMixin")) {
            Ftb264NeoAbi.rewrite(node);
        }
        *///?}
//? (fabric || neoforge) && ftbteams && >=26.4 && <26.5 {
    /*}
    @Override public void postApply(String name, ClassNode node, String mixin, IMixinInfo info) {}
}
*///?}
