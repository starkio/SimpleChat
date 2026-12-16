package me.vetustus.server.simplechat.mixin;

//? (fabric || quilt) && ftbteams && >=1.20.2 && <1.20.3 {
/*import net.minecraft.advancements.Advancement;
import net.minecraft.advancements.AdvancementHolder;
import net.minecraft.advancements.DisplayInfo;
import net.minecraft.resources.ResourceLocation;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;
import org.spongepowered.asm.mixin.injection.Slice;

import java.util.Iterator;

@Pseudo
@Mixin(targets = "dev.ftb.mods.ftblibrary.util.KnownServerRegistries", remap = false)
abstract class Ftb1202AdvancementsMixin {
    @Unique private ResourceLocation simplechat$currentAdvancementId;

    // Only the advancement loop changed in 1.20.2. Keep the holder's id for the
    // current iteration and let FTB Library process the original display data.
    @Redirect(method = "<init>(Lnet/minecraft/server/MinecraftServer;)V",
            slice = @Slice(from = @At(value = "INVOKE",
                    target = "Lnet/minecraft/class_2989;method_12893()Ljava/util/Collection;")),
            at = @At(value = "INVOKE", target = "Ljava/util/Iterator;next()Ljava/lang/Object;", ordinal = 0),
            require = 1)
    private Object simplechat$nextAdvancement(Iterator<AdvancementHolder> entries) {
        AdvancementHolder holder = entries.next();
        simplechat$currentAdvancementId = holder.id();
        return holder.value();
    }

    @Redirect(method = "<init>(Lnet/minecraft/server/MinecraftServer;)V",
            at = @At(value = "INVOKE", target = "Lnet/minecraft/class_161;method_686()Lnet/minecraft/class_185;"),
            require = 3)
    private DisplayInfo simplechat$display(Advancement advancement) {
        return advancement.display().orElse(null);
    }

    @Redirect(method = "<init>(Lnet/minecraft/server/MinecraftServer;)V",
            at = @At(value = "INVOKE", target = "Lnet/minecraft/class_161;method_688()Lnet/minecraft/class_2960;"),
            require = 1)
    private ResourceLocation simplechat$advancementId(Advancement advancement) {
        ResourceLocation id = simplechat$currentAdvancementId;
        simplechat$currentAdvancementId = null;
        return id;
    }
}
*///?}
