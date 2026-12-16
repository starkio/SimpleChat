package me.vetustus.server.simplechat.compat;

//? (fabric || neoforge) && ftbteams && >=26.4 && <26.5 {
/*import net.minecraft.commands.CommandSourceStack;
import net.minecraft.core.RegistryAccess;
import org.objectweb.asm.Opcodes;
import org.objectweb.asm.tree.ClassNode;
import org.objectweb.asm.tree.MethodInsnNode;

public final class Ftb264Abi {
    private static final String OWNER = "me/vetustus/server/simplechat/compat/Ftb264Abi";
    private static final String OLD_LOOKUP = "Lnet/minecraft/core/HolderLookup$Provider;";
    private static final String NEW_LOOKUP = "Lnet/minecraft/core/HolderGetter$Provider;";

    private Ftb264Abi() {}

    // Rewrite the removed signatures only in the listed FTB classes. The
    // surrounding FTB command handlers, checks and saved data formats are retained.
    public static void rewrite(ClassNode node) {
        for (var method : node.methods) {
            for (var instruction : method.instructions) {
                if (!(instruction instanceof MethodInsnNode call)) continue;
                switch (call.owner + "." + call.name) {
                    case "net/minecraft/util/Mth.clamp" -> {
                        if ("(III)I".equals(call.desc) || "(DDD)D".equals(call.desc) || "(FFF)F".equals(call.desc)) {
                            call.owner = OWNER;
                        }
                    }
                    case "net/minecraft/commands/CommandSourceStack.registryAccess" -> {
                        if ("()Lnet/minecraft/core/RegistryAccess;".equals(call.desc)) {
                            call.setOpcode(Opcodes.INVOKESTATIC);
                            call.owner = OWNER;
                            call.desc = "(Lnet/minecraft/commands/CommandSourceStack;)Lnet/minecraft/core/RegistryAccess;";
                        }
                    }
                    case "net/minecraft/commands/arguments/coordinates/BlockPosArgument.blockPos",
                         "net/minecraft/commands/arguments/EntityArgument.entity",
                         "net/minecraft/commands/arguments/EntityArgument.player",
                         "net/minecraft/commands/arguments/GameProfileArgument.gameProfile" -> {
                        if (call.desc.equals("()L" + call.owner + ";")) {
                            call.desc = "()Lcom/mojang/brigadier/arguments/ArgumentType;";
                        }
                    }
                    case "net/minecraft/world/level/block/entity/BlockEntity.saveWithFullMetadata",
                         "net/minecraft/world/level/storage/TagValueOutput.createWithContext",
                         "net/minecraft/world/level/storage/TagValueInput.create" ->
                            call.desc = call.desc.replace(OLD_LOOKUP, NEW_LOOKUP);
                    default -> {}
                }
            }
        }
    }

    public static RegistryAccess registryAccess(CommandSourceStack source) {
        return source.getLevel().registryAccess();
    }

    public static int clamp(int value, int lower, int upper) {
        return Math.min(Math.max(value, lower), upper);
    }

    public static double clamp(double value, double lower, double upper) {
        return value < lower ? lower : Math.min(value, upper);
    }

    public static float clamp(float value, float lower, float upper) {
        return value < lower ? lower : Math.min(value, upper);
    }
}
*///?}
