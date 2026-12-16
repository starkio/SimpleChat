package me.vetustus.server.simplechat;

import me.vetustus.server.simplechat.api.event.GlobalChatCallback;
import me.vetustus.server.simplechat.api.event.PlayerChatCallback;
import me.vetustus.server.simplechat.chat.ChatRouter;
import me.vetustus.server.simplechat.compat.Compat;
import me.vetustus.server.simplechat.config.ConfigStore;
import me.vetustus.server.simplechat.formatting.ChatFormatter;
import me.vetustus.server.simplechat.integration.Integrations;
import me.vetustus.server.simplechat.integration.IntegrationSupport;
import me.vetustus.server.simplechat.platform.Entrypoint;
import me.vetustus.server.simplechat.platform.Platform;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.players.PlayerList;
import net.minecraft.world.entity.player.ChatVisiblity;

import java.io.IOException;
import java.util.Locale;
import java.util.function.BooleanSupplier;
import java.util.function.Consumer;
import java.util.function.Function;
import java.util.logging.Level;
import java.util.logging.Logger;

public final class SimpleChat {
    private static final Logger LOGGER = Logger.getLogger("SimpleChat");
    private static volatile SimpleChat singleton;
    private final ConfigStore config;
    private final IntegrationSupport support;
    private final Integrations integrations;

    private SimpleChat(Platform platform) {
        config = new ConfigStore(platform.configDirectory().resolve("simplechat.json"));
        support = new IntegrationSupport(platform);
        integrations = new Integrations(support);
        try {
            config.load();
        } catch (IOException error) {
            LOGGER.log(Level.WARNING, "Cannot read simplechat.json. Keeping in-memory defaults.", error);
        }
        LOGGER.info("SimpleChat initialized");
    }

    public static synchronized SimpleChat initialize(Platform platform) {
        if (singleton == null) singleton = new SimpleChat(platform);
        return singleton;
    }

    public static SimpleChat instance() {
        SimpleChat value = singleton;
        return value == null ? initialize(new Entrypoint()) : value;
    }

    public ConfigStore config() { return config; }
    public IntegrationSupport support() { return support; }

    /** Called only for validated player chat. A null per-viewer value means fully filtered. */
    public boolean handle(PlayerList players, ServerPlayer sender, String original,
                          Function<ServerPlayer, String> visibleText) {
        return handle(players, sender, original, visibleText, true, () -> true, text -> {});
    }

    public boolean handle(PlayerList players, ServerPlayer sender, String original,
                          Function<ServerPlayer, String> visibleText, boolean unfiltered,
                          BooleanSupplier allow, Consumer<String> publish) {
        ChatConfig snapshot = config.current();
        if (!snapshot.isChatModEnabled() && PlayerChatCallback.EVENT.isEmpty()) return false;
        if (!players.getServer().isSameThread()) {
            players.getServer().execute(() -> {
                if (players.getPlayer(sender.getUUID()) == sender)
                    dispatch(snapshot, players, sender, original, visibleText, true, unfiltered, allow, publish);
            });
            return true;
        }
        return dispatch(snapshot, players, sender, original, visibleText, false, unfiltered, allow, publish);
    }

    private boolean dispatch(ChatConfig settings, PlayerList players, ServerPlayer sender, String original,
                             Function<ServerPlayer, String> visibleText, boolean scheduled, boolean unfiltered,
                             BooleanSupplier allow, Consumer<String> publish) {
        PlayerChatCallback.ChatMessage result = PlayerChatCallback.EVENT.invoker().result(sender, original);
        if (result.isCancelled()) return true;
        String message = result.getMessage();
        boolean enabled = settings.isChatModEnabled();
        if (!enabled && !scheduled && original.equals(message)) return false;
        ChatRouter.Route route = ChatRouter.route(settings, message);
        String body = enabled ? route.text() : message;
        if (body.trim().isEmpty()) return true;
        if (enabled && route.channel() == ChatRouter.Channel.DISABLED) {
            sender.displayClientMessage(Compat.literal("This chat channel is disabled."), false);
            return true;
        }
        IntegrationSupport.Visibility visibility = support.visibility(sender);
        if (!visibility.canChat()) {
            sender.displayClientMessage(Compat.literal("You cannot chat while vanished."), false);
            return true;
        }
        if (enabled && (!support.permitted(sender, "simplechat.use", true)
                || !support.permitted(sender, "simplechat.chat." + route.channel().name().toLowerCase(Locale.ROOT), true))) {
            sender.displayClientMessage(Compat.literal("You cannot use this chat channel."), false);
            return true;
        }
        if (!allow.getAsBoolean()) return true;
        Integrations.Lookup lookup = integrations.lookup(sender, sender.getUUID(), sender.getName().getString());
        String template = enabled ? route.format() : "<%player%> %message%";
        String suggestion = enabled ? ChatFormatter.suggestion(settings.getNicknameClickAction(), lookup) : "";
        Component normal = render(template, body, suggestion, lookup);
        boolean relay = enabled && unfiltered && !visibility.hidden() && route.channel() == ChatRouter.Channel.GLOBAL
                && ChatRouter.route(settings, original).channel() == ChatRouter.Channel.GLOBAL;
        boolean delivered = false;
        int recipients = 0;
        for (ServerPlayer player : players.getPlayers()) {
            if (player.getChatVisibility() != ChatVisiblity.FULL) continue;
            if (enabled && !route.accepts(Compat.sameWorld(player, sender), player.distanceToSqr(sender))) continue;
            if (!visibility.canSee(player)) {
                relay = false;
                continue;
            }
            String filtered = visibleText.apply(player);
            Component line = normal;
            if (!original.equals(filtered)) {
                relay = false;
                // Never splice new unfiltered content into a recipient's moderated copy.
                if (filtered == null || filtered.isEmpty() || !original.equals(message)) continue;
                String safe = enabled && original.length() > route.text().length()
                        && filtered.charAt(0) == original.charAt(0) ? filtered.substring(1) : filtered;
                if (safe.trim().isEmpty()) continue;
                line = render(template, safe, suggestion, lookup);
            }
            player.displayClientMessage(line, false);
            delivered = true;
            if (player != sender && route.channel() == ChatRouter.Channel.LOCAL
                    && visibility.visibleToSender(player)) recipients++;
        }
        if (enabled && !visibility.hidden() && route.notifyWhenAlone(recipients)) {
            sender.displayClientMessage(render(settings.getNoPlayerNearbyText(), "", "", lookup), false);
        }
        if (relay && delivered) {
            LOGGER.info(normal.getString());
            GlobalChatCallback.EVENT.publish(sender, body);
            publish.accept(body);
        }
        return true;
    }

    private static Component render(String template, String body, String suggestion, Integrations.Lookup lookup) {
        return Compat.render(ChatFormatter.format(template, body, lookup, key -> lookup.component(key) != null),
                suggestion, lookup::component);
    }
}
