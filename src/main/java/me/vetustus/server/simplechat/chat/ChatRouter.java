package me.vetustus.server.simplechat.chat;

import me.vetustus.server.simplechat.ChatConfig;

public final class ChatRouter {
    private ChatRouter() {}

    public enum Channel { LOCAL, GLOBAL, WORLD, DISABLED }

    /** Called after callbacks, once per accepted message. Only the first prefix can select a channel. */
    public static Route route(ChatConfig config, String message) {
        String channel = config.getDefaultChat();
        boolean global = message.startsWith("!");
        boolean world = message.startsWith("#");
        boolean unprefixed = !global && !world;
        if (config.isGlobalChatEnabled() && (global || unprefixed && "global".equals(channel))) {
            return new Route(config, Channel.GLOBAL, global ? message.substring(1) : message, config.getGlobalChatFormat());
        }
        if (config.isWorldChatEnabled() && (world || unprefixed && "world".equals(channel))) {
            return new Route(config, Channel.WORLD, world ? message.substring(1) : message, config.getWorldChatFormat());
        }
        // Disabled prefixes stay literal only in local chat. Never promote them to a wider audience.
        if (config.isLocalChatEnabled() && "local".equals(channel)) {
            return new Route(config, Channel.LOCAL, message, config.getLocalChatFormat());
        }
        return new Route(config, Channel.DISABLED, message, "");
    }

    public static final class Route {
        private final ChatConfig config;
        private final Channel channel;
        private final String text;
        private final String format;

        private Route(ChatConfig config, Channel channel, String text, String format) {
            this.config = config;
            this.channel = channel;
            this.text = text;
            this.format = format;
        }

        public Channel channel() { return channel; }
        public String text() { return text; }
        public String format() { return format; }

        public boolean accepts(boolean sameWorld, double distanceSquared) {
            switch (channel) {
                case LOCAL:
                    return sameWorld && distanceSquared >= 0 && distanceSquared <= config.getChatRange();
                case WORLD:
                    return sameWorld;
                case GLOBAL:
                    return true;
                case DISABLED:
                    return false;
                default:
                    throw new AssertionError(channel);
            }
        }

        /** Count successful deliveries, excluding the sender. */
        public boolean notifyWhenAlone(int otherRecipients) {
            return channel == Channel.LOCAL && otherRecipients == 0 && !config.getNoPlayerNearbyText().trim().isEmpty();
        }
    }
}
