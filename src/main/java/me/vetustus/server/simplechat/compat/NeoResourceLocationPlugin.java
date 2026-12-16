package me.vetustus.server.simplechat.compat;

//? neoforge && >=1.20.5 && <=1.20.6 && luckperms {
/*import net.neoforged.fml.loading.LoadingModList;
import org.objectweb.asm.tree.ClassNode;
import org.spongepowered.asm.mixin.extensibility.IMixinConfigPlugin;
import org.spongepowered.asm.mixin.extensibility.IMixinInfo;

import java.lang.reflect.Modifier;
import java.util.List;
import java.util.Set;

public final class NeoResourceLocationPlugin implements IMixinConfigPlugin {
    private static final Set<String> AFFECTED = Set.of("5.4.149", "5.4.150");

    @Override public boolean shouldApplyMixin(String target, String mixin) {
        if (!mixin.endsWith(".NeoResourceLocationMixin")) return true;
        return LoadingModList.get().getMods().stream()
                .anyMatch(mod -> "luckperms".equals(mod.getModId())
                        && AFFECTED.contains(mod.getVersion().toString()));
    }

    @Override public void onLoad(String mixinPackage) {}
    @Override public String getRefMapperConfig() { return null; }
    @Override public void acceptTargets(Set<String> targets, Set<String> others) {}
    @Override public List<String> getMixins() { return null; }
    @Override public void preApply(String name, ClassNode node, String mixin, IMixinInfo info) {}

    @Override public void postApply(String name, ClassNode node, String mixin, IMixinInfo info) {
        if (!mixin.endsWith(".NeoResourceLocationMixin")) return;
        // Mixin merges private static helpers. Make only the two exact factories callable.
        String returns = ")L" + node.name + ";";
        for (var method : node.methods) {
            if (method.access != (Modifier.PRIVATE | Modifier.STATIC)) continue;
            if ((method.name.equals("parse") && method.desc.equals("(Ljava/lang/String;" + returns))
                    || (method.name.equals("fromNamespaceAndPath")
                    && method.desc.equals("(Ljava/lang/String;Ljava/lang/String;" + returns))) {
                method.access = Modifier.PUBLIC | Modifier.STATIC;
            }
        }
    }
}
*///?}
