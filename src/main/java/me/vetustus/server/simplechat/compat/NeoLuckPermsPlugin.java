package me.vetustus.server.simplechat.compat;

//? neoforge && >=1.21 && <=1.21.3 && luckperms {
/*import net.neoforged.fml.loading.LoadingModList;
import org.objectweb.asm.tree.ClassNode;
import org.spongepowered.asm.mixin.extensibility.IMixinConfigPlugin;
import org.spongepowered.asm.mixin.extensibility.IMixinInfo;

import java.util.List;
import java.util.Set;

// Gate the hooks before any game classes load, including on servers without LuckPerms.
public final class NeoLuckPermsPlugin implements IMixinConfigPlugin {
    @Override
    public boolean shouldApplyMixin(String target, String mixin) {
        if (!mixin.endsWith(".NeoLuckPermsTaskMixin") && !mixin.endsWith(".NeoLuckPermsPlayerMixin")
                && !mixin.endsWith(".NeoLuckPermsCapabilityMixin")) return true;
        String version = LoadingModList.get().getMods().stream()
                .filter(mod -> "luckperms".equals(mod.getModId()))
                .map(mod -> mod.getVersion().toString()).findFirst().orElse("");
        if (mixin.endsWith(".NeoLuckPermsTaskMixin")) return "5.4.139".equals(version);
        return "5.4.139".equals(version) || "5.4.140".equals(version) || "5.4.145".equals(version);
    }

    @Override public void onLoad(String mixinPackage) {}
    @Override public String getRefMapperConfig() { return null; }
    @Override public void acceptTargets(Set<String> targets, Set<String> others) {}
    @Override public List<String> getMixins() { return null; }
    @Override public void preApply(String name, ClassNode node, String mixin, IMixinInfo info) {}
    @Override public void postApply(String name, ClassNode node, String mixin, IMixinInfo info) {}
}
*///?}
