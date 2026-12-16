package me.vetustus.server.simplechat.mixin;

//? (fabric || neoforge) && ftbteams && >=26.4 && <26.5 {
/*import me.vetustus.server.simplechat.compat.Ftb264CommandSupport;
import com.mojang.brigadier.tree.CommandNode;
import net.minecraft.commands.CommandBox;
import net.minecraft.server.permissions.PermissionSetSupplier;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import java.util.function.Predicate;

@Mixin(CommandBox.class)
abstract class Ftb264PermissionsMixin {
    @Inject(method = "convertNodePermissionCheck", at = @At("HEAD"), cancellable = true)
    private static void simplechat$convert(Predicate<?> predicate, CallbackInfoReturnable<Predicate<?>> result) {
        Predicate<PermissionSetSupplier> converted = Ftb264CommandSupport.requirement(predicate);
        if (converted != null) result.setReturnValue(converted);
    }

    @Inject(method = "canNodeRun", at = @At("HEAD"), cancellable = true)
    private static void simplechat$test(CommandNode<?> node, PermissionSetSupplier source, CallbackInfoReturnable<Boolean> result) {
        Predicate<PermissionSetSupplier> converted = Ftb264CommandSupport.requirement(node.getRequirement());
        if (converted != null) result.setReturnValue(converted.test(source));
    }
}
*///?}
