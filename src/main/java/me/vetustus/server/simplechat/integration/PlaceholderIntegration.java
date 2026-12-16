package me.vetustus.server.simplechat.integration;

import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;

/** PB4 handles one configured token at a time. Never pass it the whole chat line. */
final class PlaceholderIntegration {
    private PlaceholderIntegration() {}

    static Component resolve(String key, ServerPlayer player) throws ReflectiveOperationException {
        int space = key.indexOf(' ');
        //? <1.19 {
        /*Class<?> context = Class.forName("eu.pb4.placeholders.PlaceholderContext");
        Class<?> api = Class.forName("eu.pb4.placeholders.PlaceholderAPI");
        // PB4 1.x separates the argument with a slash.
        String token = space < 0 ? key : key.substring(0, space) + "/" + key.substring(space + 1);
        Object sender = context.getMethod("create", String.class, ServerPlayer.class).invoke(null, token, player);
        Object result = api.getMethod("parsePlaceholder", context).invoke(null, sender);
        String getter = "getText";
        *///?} else {
        String name = space < 0 ? key : key.substring(0, space);
        String argument = space < 0 ? null : key.substring(space + 1);
        //? >=1.21.11 {
        /*Object id = net.minecraft.resources.Identifier.tryParse(name);
        *///?} else {
        Object id = net.minecraft.resources.ResourceLocation.tryParse(name);
        //?}
        if (id == null) return null;
        Class<?> api = Class.forName("eu.pb4.placeholders.api.Placeholders");
        //? >=26.1 {
        /*Class<?> context = Class.forName("eu.pb4.placeholders.api.ServerPlaceholderContext");
        String method = "parseServerPlaceholder";
        String getter = "component";
        *///?} else {
        Class<?> context = Class.forName("eu.pb4.placeholders.api.PlaceholderContext");
        String method = "parsePlaceholder";
        String getter = "text";
        //?}
        Object sender = context.getMethod("of", ServerPlayer.class).invoke(null, player);
        Object result = api.getMethod(method, id.getClass(), String.class, context)
                .invoke(null, id, argument, sender);
        //?}
        if (!Boolean.TRUE.equals(result.getClass().getMethod("isValid").invoke(result))) return null;
        return (Component) result.getClass().getMethod(getter).invoke(result);
    }
}
