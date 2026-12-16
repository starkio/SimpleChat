package me.vetustus.server.simplechat.mixin;

//? (fabric || neoforge) && ftbteams && >=26.4 && <26.5 {
/*import com.mojang.brigadier.suggestion.Suggestions;
import com.mojang.brigadier.suggestion.SuggestionsBuilder;
import net.minecraft.commands.suggestions.SuggestionContext;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;
import java.util.concurrent.CompletableFuture;
import java.util.stream.Stream;

@Pseudo
@Mixin(targets = {"dev.ftb.mods.ftbteams.command.TeamArgument",
        "dev.ftb.mods.ftbteams.api.property.TeamPropertyArgument"}, remap = false)
abstract class Ftb264TeamSuggestionMixin {
    @Redirect(method = "listSuggestions", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/commands/SharedSuggestionProvider;suggest(Ljava/lang/Iterable;Lcom/mojang/brigadier/suggestion/SuggestionsBuilder;)Ljava/util/concurrent/CompletableFuture;"), require = 0)
    private static CompletableFuture<Suggestions> simplechat$iterable(Iterable<String> values, SuggestionsBuilder builder) {
        return SuggestionContext.suggest(values, builder);
    }

    @Redirect(method = "listSuggestions", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/commands/SharedSuggestionProvider;suggest(Ljava/util/stream/Stream;Lcom/mojang/brigadier/suggestion/SuggestionsBuilder;)Ljava/util/concurrent/CompletableFuture;"), require = 0)
    private static CompletableFuture<Suggestions> simplechat$stream(Stream<String> values, SuggestionsBuilder builder) {
        return SuggestionContext.suggest(values, builder);
    }
}
*///?}
