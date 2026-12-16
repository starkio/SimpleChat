package me.vetustus.server.simplechat.compat;

//? neoforge && ftbteams && >=26.4 && <26.5 {
/*import org.objectweb.asm.Opcodes;
import org.objectweb.asm.tree.AbstractInsnNode;
import org.objectweb.asm.tree.ClassNode;
import org.objectweb.asm.tree.FieldInsnNode;
import org.objectweb.asm.tree.MethodInsnNode;
import org.objectweb.asm.tree.MethodNode;
import org.objectweb.asm.tree.VarInsnNode;

public final class Ftb264NeoAbi {
    private static final String ARGUMENTS = "dev/ftb/mods/ftbteams/neoforge/ArgumentTypes";
    private static final String REGISTER = "net/neoforged/neoforge/registries/DeferredRegister";
    private static final String EVENT_BUS = "(Lnet/neoforged/bus/api/IEventBus;)V";

    private Ftb264NeoAbi() {}

    public static void rewrite(ClassNode target) {
        switch (target.name) {
            case "dev/ftb/mods/ftbteams/neoforge/FTBTeamsNeoForge" -> {
                removeLegacyArgumentRegistration(target);
                updateCloneEvent(target);
            }
            case "dev/ftb/mods/ftblibrary/neoforge/platform/NeoMiscImpl" -> updateHarvestCheck(target);
            default -> throw new IllegalArgumentException("Unexpected FTB NeoForge target " + target.name);
        }
    }

    private static void removeLegacyArgumentRegistration(ClassNode target) {
        MethodNode constructor = target.methods.stream()
                .filter(method -> method.name.equals("<init>") && method.desc.equals(EVENT_BUS))
                .findFirst().orElseThrow(() -> new IllegalStateException("Missing FTB Teams NeoForge constructor"));
        int registrations = 0;
        // The old holder links removed argument codecs in its static initializer.
        // The replacement argument codecs are supplied by the common command adapter.
        for (AbstractInsnNode instruction : constructor.instructions.toArray()) {
            if (!(instruction instanceof FieldInsnNode field) || field.getOpcode() != Opcodes.GETSTATIC
                    || !field.owner.equals(ARGUMENTS) || !field.name.equals("COMMAND_ARGUMENT_TYPES")
                    || !field.desc.equals("L" + REGISTER + ";")) continue;
            AbstractInsnNode load = nextInstruction(field);
            AbstractInsnNode invoke = nextInstruction(load);
            if (!(load instanceof VarInsnNode variable) || variable.getOpcode() != Opcodes.ALOAD || variable.var != 1
                    || !(invoke instanceof MethodInsnNode call) || call.getOpcode() != Opcodes.INVOKEVIRTUAL
                    || !call.owner.equals(REGISTER) || !call.name.equals("register") || !call.desc.equals(EVENT_BUS)) {
                throw new IllegalStateException("Unexpected FTB Teams NeoForge argument registration");
            }
            constructor.instructions.remove(field);
            constructor.instructions.remove(load);
            constructor.instructions.remove(invoke);
            registrations++;
        }
        if (registrations != 1) throw new IllegalStateException("Expected one FTB Teams NeoForge argument registration");
    }

    private static void updateCloneEvent(ClassNode target) {
        String clone = "net/neoforged/neoforge/event/entity/player/PlayerEvent$Clone";
        for (MethodNode method : target.methods) {
            for (AbstractInsnNode instruction : method.instructions) {
                if (instruction instanceof MethodInsnNode call && call.owner.equals(clone)
                        && call.name.equals("getOriginal")
                        && call.desc.equals("()Lnet/minecraft/world/entity/player/Player;")) {
                    call.desc = "()Lnet/minecraft/server/level/ServerPlayer;";
                }
            }
        }
    }

    private static void updateHarvestCheck(ClassNode target) {
        String block = "Lnet/minecraft/world/level/block/state/BlockState;";
        String oldDescriptor = "(" + block + "Lnet/minecraft/world/level/Level;Lnet/minecraft/core/BlockPos;)Z";
        for (MethodNode method : target.methods) {
            for (AbstractInsnNode instruction : method.instructions) {
                if (instruction instanceof MethodInsnNode call
                        && call.owner.equals("net/minecraft/world/entity/player/Player")
                        && call.name.equals("hasCorrectToolForDrops") && call.desc.equals(oldDescriptor)) {
                    // This is the same NeoForge event called by the removed Player overload.
                    call.setOpcode(Opcodes.INVOKESTATIC);
                    call.owner = "net/neoforged/neoforge/event/EventHooks";
                    call.name = "doPlayerHarvestCheck";
                    call.desc = "(Lnet/minecraft/world/entity/player/Player;" + block
                            + "Lnet/minecraft/world/level/BlockGetter;Lnet/minecraft/core/BlockPos;)Z";
                }
            }
        }
    }

    private static AbstractInsnNode nextInstruction(AbstractInsnNode current) {
        AbstractInsnNode next = current == null ? null : current.getNext();
        while (next != null && next.getOpcode() < 0) next = next.getNext();
        return next;
    }
}
*///?}
