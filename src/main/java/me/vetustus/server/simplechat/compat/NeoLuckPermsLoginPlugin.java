package me.vetustus.server.simplechat.compat;

//? neoforge && luckperms && ((>=1.21.9 && <=1.21.11) || (>=26.1 && <=26.1.2)) {
/*import net.neoforged.fml.loading.FMLLoader;
import org.objectweb.asm.tree.ClassNode;
import org.spongepowered.asm.mixin.extensibility.IMixinConfigPlugin;
import org.spongepowered.asm.mixin.extensibility.IMixinInfo;

import java.util.List;
import java.util.Set;

public final class NeoLuckPermsLoginPlugin implements IMixinConfigPlugin {
*///?}
//? neoforge && luckperms && >=1.21.9 && <1.21.10 {
    /*private static final Set<String> AFFECTED = Set.of("5.5.15", "5.5.17");
*///?} neoforge && luckperms && >=1.21.10 && <1.21.11 {
    /*private static final Set<String> AFFECTED = Set.of("5.5.17");
*///?} neoforge && luckperms && >=1.21.11 && <=1.21.11 {
    /*private static final Set<String> AFFECTED = Set.of("5.5.21");
*///?} neoforge && luckperms && >=26.1 && <=26.1.2 {
    /*private static final Set<String> AFFECTED = Set.of("5.5.41", "5.5.52");
*///?}
//? neoforge && luckperms && ((>=1.21.9 && <=1.21.11) || (>=26.1 && <=26.1.2)) {
    /*@Override public boolean shouldApplyMixin(String target, String mixin) {
        if (!mixin.endsWith(".NeoLuckPermsLoginMixin")) return true;
        return FMLLoader.getCurrent().getLoadingModList().getMods().stream()
                .anyMatch(mod -> "luckperms".equals(mod.getModId())
                        && AFFECTED.contains(mod.getVersion().toString()));
    }

    @Override public void onLoad(String mixinPackage) {}
    @Override public String getRefMapperConfig() { return null; }
    @Override public void acceptTargets(Set<String> targets, Set<String> others) {}
    @Override public List<String> getMixins() { return null; }
    @Override public void preApply(String name, ClassNode node, String mixin, IMixinInfo info) {}
    @Override public void postApply(String name, ClassNode node, String mixin, IMixinInfo info) {}
}
*///?}
