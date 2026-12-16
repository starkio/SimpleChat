package me.vetustus.server.simplechat.compat;

//? (fabric || neoforge) && ftbteams && >=26.4 && <26.5 {
/*import com.mojang.brigadier.StringReader;
import com.mojang.brigadier.arguments.ArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.builder.RequiredArgumentBuilder;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.arguments.GameProfileArgument;
import net.minecraft.commands.arguments.IdentifierArgument;
import net.minecraft.commands.arguments.SerializableArgument;
import net.minecraft.commands.arguments.StringArgument;
import net.minecraft.commands.suggestions.SuggestionProviders;
import net.minecraft.server.permissions.PermissionSetSupplier;
import java.util.Collection;
import java.util.function.Predicate;

public final class Ftb264CommandSupport {
    private Ftb264CommandSupport() {}

    public interface Origin {
        CommandSourceStack simplechat$source();
    }

    public interface MutableOrigin extends Origin {
        void simplechat$setSource(CommandSourceStack source);
    }

    public static CommandSourceStack source(Object context) {
        if (context instanceof CommandSourceStack direct) return direct;
        if (context instanceof Origin origin) return origin.simplechat$source();
        return null;
    }

    // FTB's legacy predicates take the original command source, including its
    // player and party data. Admission stays false when no server source exists.
    @SuppressWarnings("unchecked")
    public static Predicate<PermissionSetSupplier> requirement(Predicate<?> predicate) {
        if (predicate instanceof Requirement existing) return existing;
        String owner = predicate.getClass().getName();
        if (owner.startsWith("dev.ftb.mods.ftbteams.command.") ||
                owner.startsWith("dev.ftb.mods.ftblibrary.FTBLibraryCommands$$Lambda")) {
            return new Requirement((Predicate<CommandSourceStack>)predicate);
        }
        return null;
    }

    public record Requirement(Predicate<CommandSourceStack> original) implements Predicate<PermissionSetSupplier> {
        @Override public boolean test(PermissionSetSupplier context) {
            CommandSourceStack source = Ftb264CommandSupport.source(context);
            return source != null && original.test(source);
        }
    }

    @SuppressWarnings("unchecked")
    public static <T> RequiredArgumentBuilder<CommandSourceStack, T> argument(String name, ArgumentType<T> argument) {
        if (argument instanceof StringArgumentType legacy) {
            SerializableArgument<String> nativeString = switch (legacy.getType()) {
                case SINGLE_WORD -> StringArgument.Word.INSTANCE;
                case QUOTABLE_PHRASE -> StringArgument.Quoted.INSTANCE;
                case GREEDY_PHRASE -> StringArgument.Greedy.INSTANCE;
            };
            argument = (ArgumentType<T>) nativeString.toBrigadier();
        } else {
            SerializableArgument<?> wire = switch (argument.getClass().getName()) {
                case "dev.ftb.mods.ftbteams.command.TeamArgument" -> GameProfileArgument.INSTANCE;
                case "dev.ftb.mods.ftbteams.api.property.TeamPropertyArgument" -> IdentifierArgument.INSTANCE;
                default -> null;
            };
            if (wire != null) {
                ArgumentType<T> original = argument;
                RequiredArgumentBuilder<CommandSourceStack, T> builder =
                        RequiredArgumentBuilder.argument(name, new LegacyArgument<>(argument, wire).toBrigadier());
                return builder.suggests(SuggestionProviders.serverOnly((server, context, suggestions) -> {
                    CommandSourceStack source = source(context.getSource());
                    return source == null ? suggestions.buildFuture()
                            : original.listSuggestions(copyForSource(context, source), suggestions);
                }));
            }
        }
        return RequiredArgumentBuilder.argument(name, argument);
    }

    @SuppressWarnings("unchecked")
    private static CommandContext<CommandSourceStack> copyForSource(CommandContext<?> context, CommandSourceStack source) {
        return ((CommandContext<CommandSourceStack>)context).copyFor(source);
    }

    public static final class LegacyArgument<T> implements SerializableArgument.ContextFree<T> {
        private final ArgumentType<T> original;
        private final SerializableArgument<?> wire;
        private final Type<LegacyArgument<T>> type = SerializableArgument.singletonType(this);

        LegacyArgument(ArgumentType<T> original, SerializableArgument<?> wire) {
            this.original = original;
            this.wire = wire;
        }
        public SerializableArgument<?> wire() { return wire; }

        @Override public Type<LegacyArgument<T>> type() { return type; }
        @Override public T parse(StringReader reader) throws CommandSyntaxException { return original.parse(reader); }
        @Override public Collection<String> getExamples() { return original.getExamples(); }
    }
}
*///?}
