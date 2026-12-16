package me.vetustus.server.simplechat.commands;

import com.mojang.brigadier.CommandDispatcher;
import me.vetustus.server.simplechat.compat.Compat;
import me.vetustus.server.simplechat.config.ConfigStore;
import me.vetustus.server.simplechat.integration.IntegrationSupport;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;

import java.io.IOException;
import java.util.logging.Level;
import java.util.logging.Logger;

public final class ReloadCommand {
    private ReloadCommand() {}

    public static void register(CommandDispatcher<CommandSourceStack> dispatcher, ConfigStore config,
                                IntegrationSupport support) {
        // 26.4 serializes command requirements and rejects player-specific predicates.
        // Both executors independently authorize the live source, including LuckPerms.
        dispatcher.register(Commands.literal("simplechat")
                //? <26.4 {
                .requires(source -> allowed(source, support, false) || allowed(source, support, true))
                //?}
                .executes(ctx -> reload(ctx.getSource(), config, support))
                .then(Commands.literal("reload")
                        //? <26.4 {
                        .requires(source -> allowed(source, support, false))
                        //?}
                        .executes(ctx -> reload(ctx.getSource(), config, support)))
                .then(Commands.literal("clear")
                        //? <26.4 {
                        .requires(source -> allowed(source, support, true))
                        //?}
                        .executes(ctx -> clear(ctx.getSource(), support))));
    }

    private static boolean allowed(CommandSourceStack source, IntegrationSupport support, boolean clear) {
        boolean fallback = Compat.operator(source, clear);
        return source.getEntity() instanceof ServerPlayer
                ? support.permitted((ServerPlayer) source.getEntity(), clear ? "simplechat.clear" : "simplechat.reload", fallback)
                : fallback;
    }

    private static int reload(CommandSourceStack source, ConfigStore config, IntegrationSupport support) {
        if (!allowed(source, support, false)) return denied(source);
        try {
            config.load();
            Compat.success(source, "Settings are reloaded!");
            return 1;
        } catch (IOException ex) {
            Logger.getLogger("SimpleChat").log(Level.WARNING, "Failed to reload simplechat.json", ex);
            source.sendFailure(Compat.literal("Failed to reload settings. Previous configuration kept."));
            return 0;
        }
    }

    private static int clear(CommandSourceStack source, IntegrationSupport support) {
        if (!allowed(source, support, true)) return denied(source);
        // Vanilla has no server command to erase a client's history. Scroll the viewport once.
        Component spacer = Compat.literal(String.join("", java.util.Collections.nCopies(100, "\n")));
        for (ServerPlayer player : source.getServer().getPlayerList().getPlayers()) {
            player.displayClientMessage(spacer, false);
        }
        Compat.success(source, "Chat cleared!");
        return 1;
    }

    private static int denied(CommandSourceStack source) {
        source.sendFailure(Compat.literal("Insufficient permissions."));
        return 0;
    }
}
