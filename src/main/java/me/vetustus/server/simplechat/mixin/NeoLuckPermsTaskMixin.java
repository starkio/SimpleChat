package me.vetustus.server.simplechat.mixin;

//? neoforge && >=1.21 && <=1.21.3 && luckperms {
/*import me.vetustus.server.simplechat.compat.NeoLuckPerms;
import net.minecraft.server.network.ConfigurationTask;
import net.neoforged.neoforge.network.event.RegisterConfigurationTasksEvent;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyVariable;

@Mixin(value = RegisterConfigurationTasksEvent.class, remap = false)
abstract class NeoLuckPermsTaskMixin {
    @ModifyVariable(method = "register", at = @At("HEAD"), argsOnly = true)
    private ConfigurationTask simplechat$completeLogin(ConfigurationTask task) {
        if (!"me.lucko.luckperms.neoforge.util.AsyncConfigurationTask".equals(task.getClass().getName())
                || !new ConfigurationTask.Type("luckperms:user_login").equals(task.type())) return task;
        RegisterConfigurationTasksEvent event = (RegisterConfigurationTasksEvent) (Object) this;
        return new NeoLuckPerms.UserLogin(task, event.getListener());
    }
}
*///?}
