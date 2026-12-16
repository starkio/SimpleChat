import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Map;
import java.util.Set;

import org.objectweb.asm.ClassReader;
import org.objectweb.asm.ClassWriter;
import org.objectweb.asm.Opcodes;
import org.objectweb.asm.commons.ClassRemapper;
import org.objectweb.asm.commons.SimpleRemapper;
import org.objectweb.asm.tree.ClassNode;
import org.objectweb.asm.tree.FieldInsnNode;
import org.objectweb.asm.tree.FrameNode;
import org.objectweb.asm.tree.MethodInsnNode;
import org.objectweb.asm.tree.VarInsnNode;

class Vanish119Backport {
    // Transform only the pinned Vanish binary. Keep its original packet and visibility logic.
    private static final String CHAT_KEY = "net/minecraft/class_5321";
    private static final String OLD_MESSAGE = "(Lnet/minecraft/class_2561;Z)V";
    private static final String NEW_MESSAGE = "(Lnet/minecraft/class_2561;L" + CHAT_KEY + ";)V";
    private static final Set<String> WRAPPERS = Set.of("vanish_hideDeathMessage3", "vanish_hideJoinMessage",
            "vanish_hideAdvancementMessage", "vanish_hideLeaveMessage");

    public static void main(String[] args) throws IOException {
        int wrapping = 0;
        int serverMessages = 0;
        try (var files = Files.walk(Path.of(args[0]))) {
            for (Path path : files.filter(p -> p.toString().endsWith(".class")).toList()) {
                ClassReader reader = new ClassReader(Files.readAllBytes(path));
                if (!reader.getClassName().startsWith("me/drex/vanish/")) continue;
                var node = new ClassNode();
                boolean manager = reader.getClassName().equals("me/drex/vanish/util/VanishManager");
                Map<String, String> types = manager
                        ? Map.of("net/minecraft/class_7471", "net/minecraft/class_5837",
                                 "net/minecraft/class_2556$class_7602", CHAT_KEY)
                        : Map.of("net/minecraft/class_7648", "io/netty/util/concurrent/GenericFutureListener");
                reader.accept(new ClassRemapper(node, new SimpleRemapper(types)), ClassReader.EXPAND_FRAMES);
                if (manager) {
                    node.innerClasses.removeIf(entry -> entry.name.equals(CHAT_KEY));
                }
                for (var method : node.methods) {
                    boolean wrap = WRAPPERS.contains(method.name);
                    if (wrap) {
                        String start = "(Lnet/minecraft/class_3324;Lnet/minecraft/class_2561;Z";
                        if (!method.desc.startsWith(start)) throw new IllegalStateException(method.desc);
                        String replacement = "(Lnet/minecraft/class_3324;Lnet/minecraft/class_2561;L" + CHAT_KEY + ";";
                        method.desc = method.desc.replace(start, replacement);
                        if (method.signature != null) method.signature = method.signature.replace(start, replacement);
                    }
                    for (var insn : method.instructions.toArray()) {
                        if (wrap && insn instanceof FrameNode frame && frame.local.size() > 3
                                && Integer.valueOf(Opcodes.INTEGER).equals(frame.local.get(3))) {
                            frame.local.set(3, CHAT_KEY);
                        }
                        if (!(insn instanceof MethodInsnNode call)) continue;
                        if (wrap && call.owner.equals("java/lang/Boolean") && call.name.equals("valueOf")
                                && call.desc.equals("(Z)Ljava/lang/Boolean;")) {
                            if (!(call.getPrevious() instanceof VarInsnNode load)
                                    || load.var != 3 || load.getOpcode() != Opcodes.ILOAD) {
                                throw new IllegalStateException("Unexpected wrapper stack in " + method.name);
                            }
                            load.setOpcode(Opcodes.ALOAD);
                            method.instructions.remove(call);
                            wrapping++;
                        }
                        if (manager && call.desc.equals(OLD_MESSAGE)
                                && (call.owner.equals("net/minecraft/class_3324") && call.name.equals("method_43514")
                                    || call.owner.equals("net/minecraft/class_3222") && call.name.equals("method_43502"))) {
                            var key = call.getPrevious();
                            if (key.getOpcode() != Opcodes.ICONST_0 && key.getOpcode() != Opcodes.ICONST_1) {
                                throw new IllegalStateException("Unexpected message type in " + method.name);
                            }
                            String field = key.getOpcode() == Opcodes.ICONST_1 ? "field_11733" : "field_11735";
                            method.instructions.set(key, new FieldInsnNode(Opcodes.GETSTATIC,
                                    "net/minecraft/class_2556", field, "L" + CHAT_KEY + ";"));
                            call.desc = NEW_MESSAGE;
                            serverMessages++;
                        }
                    }
                }
                var writer = new ClassWriter(ClassWriter.COMPUTE_MAXS);
                node.accept(writer);
                Files.write(path, writer.toByteArray());
            }
        }
        if (wrapping != 4 || serverMessages != 3) {
            throw new IllegalStateException("Unexpected provider code: " + wrapping + ", " + serverMessages);
        }
    }
}
