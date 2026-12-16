package me.vetustus.server.simplechat.compat;

//? fabric && ftbteams && >=26.4 && <26.5 {
/*import org.objectweb.asm.Opcodes;
import org.objectweb.asm.Type;
import org.objectweb.asm.tree.AbstractInsnNode;
import org.objectweb.asm.tree.ClassNode;
import org.objectweb.asm.tree.LdcInsnNode;
import org.objectweb.asm.tree.MethodInsnNode;
import org.objectweb.asm.tree.TypeInsnNode;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

final class Ftb264FabricAbi {
    private static final String REGISTRY = "net/fabricmc/fabric/api/command/v2/ArgumentTypeRegistry";
    private static final String ARGUMENT_REGISTRATION =
            "(Lnet/minecraft/resources/Identifier;Ljava/lang/Class;Lnet/minecraft/commands/synchronization/ArgumentTypeInfo;)V";
    private static final String TEAMS_API = "dev/ftb/mods/ftbteams/api/FTBTeamsAPI";
    private static final String IDENTIFIER = "(Ljava/lang/String;)Lnet/minecraft/resources/Identifier;";
    private static final String TEAM = "dev/ftb/mods/ftbteams/command/TeamArgument";
    private static final String PROPERTY = "dev/ftb/mods/ftbteams/api/property/TeamPropertyArgument";

    private Ftb264FabricAbi() {}

    static void removeLegacyArguments(ClassNode target) {
        var initializer = target.methods.stream().filter(method -> method.name.equals("onInitialize") && method.desc.equals("()V"))
                .findFirst().orElseThrow(() -> new IllegalStateException("Missing FTB Teams Fabric initializer"));
        Set<String> arguments = new HashSet<>();
        for (AbstractInsnNode insn : initializer.instructions.toArray()) {
            if (!(insn instanceof MethodInsnNode registration) || !matches(registration, Opcodes.INVOKESTATIC,
                    REGISTRY, "registerArgumentType", ARGUMENT_REGISTRATION)) continue;
            List<AbstractInsnNode> sequence = precedingInstructions(registration);
            if (sequence.size() != 7 || !(sequence.get(6) instanceof LdcInsnNode name)
                    || !(sequence.get(5) instanceof MethodInsnNode id)
                    || !matches(id, Opcodes.INVOKESTATIC, TEAMS_API, "id", IDENTIFIER)
                    || !(sequence.get(4) instanceof LdcInsnNode argument) || !(argument.cst instanceof Type type)
                    || !(sequence.get(3) instanceof TypeInsnNode serializer) || serializer.getOpcode() != Opcodes.NEW
                    || sequence.get(2).getOpcode() != Opcodes.DUP
                    || !(sequence.get(1) instanceof MethodInsnNode constructor)
                    || !matches(constructor, Opcodes.INVOKESPECIAL, serializer.desc, "<init>", "()V")
                    || !expectedArgument(name.cst, type.getInternalName())
                    || !serializer.desc.equals(type.getInternalName() + "$Info")
                    || !arguments.add((String) name.cst)) {
                throw new IllegalStateException("Unexpected legacy FTB Teams Fabric argument registration");
            }
            sequence.forEach(initializer.instructions::remove);
        }
        if (!arguments.equals(Set.of("team", "team_property"))) {
            throw new IllegalStateException("Missing legacy FTB Teams Fabric argument registration");
        }
    }

    private static List<AbstractInsnNode> precedingInstructions(AbstractInsnNode end) {
        List<AbstractInsnNode> sequence = new ArrayList<>();
        for (AbstractInsnNode insn = end; sequence.size() < 7 && insn != null; insn = insn.getPrevious()) {
            if (insn.getOpcode() >= 0) sequence.add(insn);
        }
        return sequence;
    }

    private static boolean matches(MethodInsnNode method, int opcode, String owner, String name, String descriptor) {
        return method.getOpcode() == opcode && method.owner.equals(owner) && method.name.equals(name)
                && method.desc.equals(descriptor);
    }

    private static boolean expectedArgument(Object name, String type) {
        return "team".equals(name) && TEAM.equals(type) || "team_property".equals(name) && PROPERTY.equals(type);
    }
}
*///?}
