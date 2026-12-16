package me.vetustus.server.simplechat;

import com.google.gson.annotations.SerializedName;

/** Immutable configuration snapshot. A reader must keep the same snapshot for an entire message. */
public final class ChatConfig {
    public static final String CONFIG_PATH = "config/simplechat.json";

    @SerializedName("enable_chat_mod")
    private final boolean isChatModEnabled;
    @SerializedName("enable_local_chat")
    private final boolean isLocalChatEnabled;
    @SerializedName("enable_global_chat")
    private final boolean isGlobalChatEnabled;
    @SerializedName("enable_world_chat")
    private final boolean isWorldChatEnabled;
    @SerializedName("default_chat")
    private final String defaultChat;
    @SerializedName("local_chat_format")
    private final String localChatFormat;
    @SerializedName("global_chat_format")
    private final String globalChatFormat;
    @SerializedName("world_chat_format")
    private final String worldChatFormat;
    @SerializedName("no_players_nearby_text")
    private final String noPlayerNearbyText;
    @SerializedName("nickname_click_action")
    private final String nicknameClickAction;
    @SerializedName("chat_range")
    private final int chatRange;

    public ChatConfig() {
        isChatModEnabled = true;
        isLocalChatEnabled = true;
        isGlobalChatEnabled = true;
        isWorldChatEnabled = false;
        defaultChat = "local";
        String author = "&7%ftbteams:team%&r%luckperms:prefix%&r%player%&7:&r ";
        localChatFormat = author + "&7%message%";
        globalChatFormat = "&8[&2G&8] " + author + "&e%message%";
        worldChatFormat = "&8[&9W&8] " + author + "&e%message%";
        noPlayerNearbyText = "&fNo players nearby. Please use &e!<message> &ffor global chat.";
        nicknameClickAction = "/msg %player% ";
        chatRange = 100;
    }

    public boolean isChatModEnabled() {
        return isChatModEnabled;
    }

    public boolean isLocalChatEnabled() {
        return isLocalChatEnabled;
    }

    public boolean isGlobalChatEnabled() {
        return isGlobalChatEnabled;
    }

    public boolean isWorldChatEnabled() {
        return isWorldChatEnabled;
    }

    public String getDefaultChat() {
        return defaultChat;
    }

    public String getNicknameClickAction() {
        return nicknameClickAction;
    }

    public int getRadius() {
        return chatRange;
    }

    /** The historical range getter returns a squared distance. Widen before multiplication. */
    public long getChatRange() {
        return (long) chatRange * chatRange;
    }

    public String getGlobalChatFormat() {
        return globalChatFormat;
    }

    public String getWorldChatFormat() {
        return worldChatFormat;
    }

    public String getNoPlayerNearbyText() {
        return noPlayerNearbyText;
    }

    public String getLocalChatFormat() {
        return localChatFormat;
    }
}
