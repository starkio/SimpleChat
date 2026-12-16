import groovy.json.JsonSlurper

stonecutter active file(".sc_active_version")
val integrationTargets = ((JsonSlurper().parse(file("versions/matrix.json")) as Map<*, *>)["targets"] as List<*>)
    .map { it as Map<*, *> }.associate { it["id"] as String to it["integrations"] as Map<*, *> }
stonecutter parameters {
    constants.match(current.project.substringAfterLast('-'), "fabric", "quilt", "neoforge", "forge")
    val available = integrationTargets.getValue(current.project)
    for (id in listOf("luckperms", "ftbteams", "placeholder", "vanish")) constants.put(id, available[id] != null)
    // The NeoForge port keeps PB4's public API but registers its own FML mod id.
    replacements.string(current.project.endsWith("-neoforge") && available["placeholder"] != null) {
        replace("\"placeholder-api\"", "\"placeholder_api_neoforge\"")
    }
    replacements.string(current.parsed >= "26.1") {
        replace("displayClientMessage(", "sendSystemMessage(")
    }
    replacements.string(current.project.endsWith("-forge") && current.parsed >= "26.1") {
        replace("ModList.get().isLoaded(", "ModList.isLoaded(")
        replace("ModList.get().getModContainerById(", "ModList.getModContainerById(")
    }

    // 1.16.5 Forge uses Mojang member names but MCP class names. The
    // corresponding Fabric and Quilt source sets stay in Mojang's namespace.
    val mcpClasses = current.project == "1.16.5-forge"
    for ((official, mcp) in mapOf(
        "ChatFormatting" to "util.text.TextFormatting",
        "commands.CommandSourceStack" to "command.CommandSource",
        "commands.Commands" to "command.Commands",
        "network.chat.ChatType" to "util.text.ChatType",
        "network.chat.ClickEvent" to "util.text.event.ClickEvent",
        "network.chat.Component" to "util.text.ITextComponent",
        "network.chat.MutableComponent" to "util.text.IFormattableTextComponent",
        "network.chat.Style" to "util.text.Style",
        "network.chat.TextColor" to "util.text.Color",
        "network.chat.TextComponent" to "util.text.StringTextComponent",
        "network.chat.TranslatableComponent" to "util.text.TranslationTextComponent",
        "server.level.ServerPlayer" to "entity.player.ServerPlayerEntity",
        "server.players.PlayerList" to "server.management.PlayerList",
        "world.entity.player.ChatVisiblity" to "entity.player.ChatVisibility"
    )) {
        replacements.string(mcpClasses) {
            replace("net.minecraft.$official", "net.minecraft.$mcp")
        }
        val from = official.substringAfterLast('.')
        val to = mcp.substringAfterLast('.')
        if (from != to) replacements.regex(mcpClasses) {
            replace("""(?<![.\w])$from\b""", to)
            reverse("""(?<![.\w])$to\b""", from)
        }
    }
}

apply(from = "build-logic/root.gradle")
