package me.vetustus.server.simplechat.compat;

import me.vetustus.server.simplechat.formatting.ChatFormatter;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.network.chat.ClickEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.network.chat.Style;
import net.minecraft.server.level.ServerPlayer;

import java.util.List;
import java.util.function.Function;

public final class Compat {
    private Compat() {}

    public static MutableComponent literal(String text) {
        //? >=1.19 {
        return Component.literal(text);
        //?} else {
        /*return new net.minecraft.network.chat.TextComponent(text);
        *///?}
    }

    public static Component render(List<ChatFormatter.Segment> segments, String suggestion,
                                   Function<String, Component> components) {
        MutableComponent line = literal("");
        for (ChatFormatter.Segment part : segments) {
            Style style = Style.EMPTY;
            if (part.color() != null) style = style.withColor(net.minecraft.network.chat.TextColor.fromRgb(part.color()));
            if (part.bold()) style = style.withBold(true);
            if (part.italic()) style = style.withItalic(true);
            if (part.underlined()) style = style.applyFormat(net.minecraft.ChatFormatting.UNDERLINE);
            if (part.strikethrough()) style = style.applyFormat(net.minecraft.ChatFormatting.STRIKETHROUGH);
            if (part.obfuscated()) style = style.applyFormat(net.minecraft.ChatFormatting.OBFUSCATED);
            if (part.nickname() && !suggestion.isEmpty()) {
                //? >=1.21.5 {
                /*style = style.withClickEvent(new ClickEvent.SuggestCommand(suggestion));
                *///?} else {
                style = style.withClickEvent(new ClickEvent(ClickEvent.Action.SUGGEST_COMMAND, suggestion));
                //?}
            }
            Component rich = part.key() == null ? null : components.apply(part.key());
            line.append(rich == null ? literal(part.text()).setStyle(style) : literal("").setStyle(style).append(rich));
        }
        return line;
    }

    public static boolean sameWorld(ServerPlayer left, ServerPlayer right) {
        //? >=1.20 {
        return left.level().dimension().equals(right.level().dimension());
        //?} else {
        /*return left.level.dimension().equals(right.level.dimension());
        *///?}
    }

    public static boolean operator(CommandSourceStack source, boolean clear) {
        //? >=26.4 {
        /*return net.minecraft.commands.Commands.hasPermission(clear ? net.minecraft.commands.CommandPermissionLevels.LEVEL_GAMEMASTERS
                : net.minecraft.commands.CommandPermissionLevels.LEVEL_MODERATORS).test(source);
        *///?} >=1.21.11 {
        /*return net.minecraft.commands.Commands.hasPermission(clear ? net.minecraft.commands.Commands.LEVEL_GAMEMASTERS
                : net.minecraft.commands.Commands.LEVEL_MODERATORS).test(source);
        *///?} else {
        return source.hasPermission(clear ? 2 : 1);
        //?}
    }

    public static void success(CommandSourceStack source, String text) {
        //? >=1.20 {
        source.sendSuccess(() -> literal(text), false);
        //?} else {
        /*source.sendSuccess(literal(text), false);
        *///?}
    }
}
