package me.vetustus.server.simplechat.mixin;

//? neoforge && ftbteams && >=26.3 && <26.5 {
/*import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.neoforged.neoforge.network.handling.IPayloadHandler;
import net.neoforged.neoforge.network.registration.PayloadRegistrar;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Pseudo
@Mixin(targets = "dev.ftb.mods.ftblibrary.neoforge.platform.networking.NeoNetworkRegistryImpl", remap = false)
abstract class Ftb263NeoPayloadMixin {
    @Redirect(method = "registerS2C", at = @At(value = "INVOKE",
            target = "Lnet/neoforged/neoforge/network/registration/PayloadRegistrar;playToClient(Lnet/minecraft/network/protocol/common/custom/CustomPacketPayload$Type;Lnet/minecraft/network/codec/StreamCodec;Lnet/neoforged/neoforge/network/handling/IPayloadHandler;)Lnet/neoforged/neoforge/network/registration/PayloadRegistrar;"))
    private <T extends CustomPacketPayload> PayloadRegistrar simplechat$registerToClient(
            PayloadRegistrar registrar, CustomPacketPayload.Type<T> type,
            StreamCodec<? super RegistryFriendlyByteBuf, T> codec, IPayloadHandler<T> handler) {
        return simplechat$optionalFtb(registrar, type).playToClient(type, codec, handler);
    }

    @Redirect(method = "registerC2S", at = @At(value = "INVOKE",
            target = "Lnet/neoforged/neoforge/network/registration/PayloadRegistrar;playToServer(Lnet/minecraft/network/protocol/common/custom/CustomPacketPayload$Type;Lnet/minecraft/network/codec/StreamCodec;Lnet/neoforged/neoforge/network/handling/IPayloadHandler;)Lnet/neoforged/neoforge/network/registration/PayloadRegistrar;"))
    private <T extends CustomPacketPayload> PayloadRegistrar simplechat$registerToServer(
            PayloadRegistrar registrar, CustomPacketPayload.Type<T> type,
            StreamCodec<? super RegistryFriendlyByteBuf, T> codec, IPayloadHandler<T> handler) {
        return simplechat$optionalFtb(registrar, type).playToServer(type, codec, handler);
    }

    @Unique
    private static PayloadRegistrar simplechat$optionalFtb(PayloadRegistrar registrar, CustomPacketPayload.Type<?> type) {
        String namespace = type.id().getNamespace();
        return "ftbteams".equals(namespace) || "ftblibrary".equals(namespace) ? registrar.optional() : registrar;
    }
}
*///?}
