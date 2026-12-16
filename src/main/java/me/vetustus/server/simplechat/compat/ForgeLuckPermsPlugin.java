package me.vetustus.server.simplechat.compat;

//? forge && >=1.21 && <=1.21.5 && luckperms {
/*import net.minecraftforge.fml.loading.LoadingModList;
import org.objectweb.asm.tree.ClassNode;
import org.spongepowered.asm.mixin.extensibility.IMixinConfigPlugin;
import org.spongepowered.asm.mixin.extensibility.IMixinInfo;

import java.lang.reflect.Modifier;
import java.util.List;
import java.util.Set;

// Only the affected LuckPerms builds need the additional factory method.
// Use Forge's discovery data here: the normal mod containers do not yet exist.
public final class ForgeLuckPermsPlugin implements IMixinConfigPlugin {
    private static final Set<String> AFFECTED = Set.of("5.4.133", "5.4.139", "5.4.140",
            "5.4.145", "5.4.150", "5.4.158", "5.5.0", "5.5.4");

    @Override
    public boolean shouldApplyMixin(String target, String mixin) {
        if (!mixin.endsWith(".ForgeLuckPermsMixin")) return true;
        return LoadingModList.get().getMods().stream()
                .anyMatch(mod -> "luckperms".equals(mod.getModId())
                        && AFFECTED.contains(mod.getVersion().toString()));
    }

    @Override public void onLoad(String mixinPackage) {}
    @Override public String getRefMapperConfig() { return null; }
    @Override public void acceptTargets(Set<String> targets, Set<String> others) {}
    @Override public List<String> getMixins() { return null; }
    @Override public void preApply(String name, ClassNode node, String mixin, IMixinInfo info) {}
    @Override
    public void postApply(String name, ClassNode node, String mixin, IMixinInfo info) {
        if (!mixin.endsWith(".ForgeLuckPermsMixin")) return;
        // Mixin requires static helpers to be private while merging. Expose only
        // this forwarding method to the binary caller in LuckPerms afterwards.
        for (var method : node.methods) {
            if (method.name.equals("m_339182_") && method.access == (Modifier.PRIVATE | Modifier.STATIC)
                    && method.desc.equals("(Ljava/lang/String;Ljava/lang/String;)L" + node.name + ";")) {
                method.access = Modifier.PUBLIC | Modifier.STATIC;
            }
        }
    }
}
*///?}
