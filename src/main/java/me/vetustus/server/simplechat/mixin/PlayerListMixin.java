package me.vetustus.server.simplechat.mixin;

import me.vetustus.server.simplechat.SimpleChat;
import net.minecraft.network.chat.ChatType;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.players.PlayerList;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

//? >=1.19 {
import net.minecraft.network.chat.PlayerChatMessage;
//?} else {
/*import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.TranslatableComponent;
import java.util.UUID;
import java.util.function.Function;
*///?}

/** Hook only the last player broadcast. Commands, validation, acknowledgments and spam checks stay vanilla. */
// At HEAD, the later-applied injection must run before Fabric emits CHAT_MESSAGE.
@Mixin(value = PlayerList.class, priority = 900)
abstract class PlayerListMixin {
    //? >=1.19.1 {
    @Inject(method = "broadcastChatMessage(Lnet/minecraft/network/chat/PlayerChatMessage;Lnet/minecraft/server/level/ServerPlayer;Lnet/minecraft/network/chat/ChatType$Bound;)V",
            at = @At("HEAD"), cancellable = true)
    private void simplechat$chat(PlayerChatMessage message, ServerPlayer sender, ChatType.Bound type, CallbackInfo ci) {
        PlayerList players = (PlayerList) (Object) this;
        //? >=1.19.3 {
        String raw = message.signedContent();
        //?} else {
        /*String raw = message.signedContent().plain();
        *///?}
        boolean handled = SimpleChat.instance().handle(players, sender, raw, target ->
                sender.shouldFilterMessageTo(target) ? message.filterMask().apply(raw) : raw,
                message.filterMask().isEmpty(),
                //? fabric || quilt {
                () -> me.vetustus.server.simplechat.integration.FabricChat.allow(message, sender, type),
                body -> me.vetustus.server.simplechat.integration.FabricChat.publish(body, sender, type)
                //?} else {
                /*() -> true, body -> {}
                *///?}
        );
        if (handled) {
            //? <1.19.3 {
            /*net.minecraft.network.chat.OutgoingPlayerChatMessage.create(message).sendHeadersToRemainingPlayers(players);
            *///?}
            ci.cancel();
        }
    }
    //?} >=1.19 {
    /*@Inject(method = "broadcastChatMessage(Lnet/minecraft/server/network/FilteredText;Lnet/minecraft/server/level/ServerPlayer;Lnet/minecraft/resources/ResourceKey;)V",
            at = @At("HEAD"), cancellable = true)
    private void simplechat$chat(net.minecraft.server.network.FilteredText<PlayerChatMessage> text, ServerPlayer sender,
                                 net.minecraft.resources.ResourceKey<ChatType> type, CallbackInfo ci) {
        if (!ChatType.CHAT.equals(type)) return;
        String raw = text.raw().signedContent().getString();
        if (SimpleChat.instance().handle((PlayerList) (Object) this, sender, raw, target -> {
            PlayerChatMessage filtered = text.filter(sender, target);
            return filtered == null ? null : filtered.signedContent().getString();
        })) ci.cancel();
    }
    *///?} else {
    /*private static String simplechat$plain(Component message) {
        if (!(message instanceof TranslatableComponent)) return null;
        TranslatableComponent line = (TranslatableComponent) message;
        if (!"chat.type.text".equals(line.getKey()) || line.getArgs().length != 2) return null;
        Object body = line.getArgs()[1];
        return body instanceof Component ? ((Component) body).getString() : String.valueOf(body);
    }
    *///?}

    //? >=1.17 && <1.19 {
    /*@Inject(method = "broadcastMessage(Lnet/minecraft/network/chat/Component;Ljava/util/function/Function;Lnet/minecraft/network/chat/ChatType;Ljava/util/UUID;)V",
            at = @At("HEAD"), cancellable = true)
    private void simplechat$chat(Component line, Function<ServerPlayer, Component> filter,
                                 ChatType type, UUID id, CallbackInfo ci) {
    *///?} <1.17 {
    /*@Inject(method = "broadcastMessage", at = @At("HEAD"), cancellable = true)
    private void simplechat$chat(Component line, ChatType type, UUID id, CallbackInfo ci) {
        Function<ServerPlayer, Component> filter = player -> line;
    *///?}
        //? <1.19 {
        /*PlayerList players = (PlayerList) (Object) this;
        ServerPlayer sender = players.getPlayer(id);
        String raw = simplechat$plain(line);
        if (type != ChatType.CHAT || sender == null || raw == null) return;
        if (SimpleChat.instance().handle(players, sender, raw, target -> simplechat$plain(filter.apply(target)))) ci.cancel();
    }
    *///?}
}
