# SimpleChat 2 API

The public API lives in `me.vetustus.server.simplechat.api.event` and `me.vetustus.server.simplechat.api`. SimpleChat uses Mojang mappings. If your project uses Yarn, remap the dependency to your mappings. Use the JAR for the same Minecraft version and loader as your add-on. If your integration is optional, load classes that reference this API only when `simplechat` is installed.

## Message handling

Register your listener once during initialization. It receives the sender and the current message before SimpleChat selects a channel. The text may start with `!` or `#`. Changing that prefix can change who receives the message. Use a placeholder for formatting changes that should leave routing intact.

```java
import me.vetustus.server.simplechat.api.event.PlayerChatCallback;
import me.vetustus.server.simplechat.api.event.PlayerChatCallback.ChatMessage;

PlayerChatCallback listener = (player, text) -> {
    ChatMessage result = new ChatMessage(player, text);
    if (text.trim().isEmpty()) {
        result.setCancelled(true);
    } else if (text.equals("Hello!")) {
        result.setMessage("Welcome!");
    }
    return result;
};

PlayerChatCallback.EVENT.register(listener);
```

- `getPlayer()`, `getMessage()`, `setMessage(String)`, `isCancelled()`, and `setCancelled(boolean)` are still available. A `null` message becomes an empty string.
- Listeners run in registration order. Each receives the previous listener’s edited text and the original sender.
- Cancelling the message stops the chain. If a listener returns `null` or throws a `RuntimeException` or `LinkageError`, SimpleChat logs a warning and cancels delivery.
- SimpleChat takes a snapshot of listeners for each invocation. Pass the **same instance** to `PlayerChatCallback.EVENT.unregister(listener)` to unsubscribe. Changes take effect with the next message.
- Keep network and storage operations off the server thread. SimpleChat handles delivery for accepted messages.

The call `PlayerChatCallback.EVENT.register(...)` is unchanged. The static field `EVENT` now has type `PlayerChatCallback.Event`. Rebuild add-ons compiled against 1.x. If you used Fabric event phases or cast the event to `Event<PlayerChatCallback>`, register the listeners in the order you want them to run. Yarn’s `ServerPlayerEntity` corresponds to `ServerPlayer` in Mojang mappings.

## Discord bridges

On any loader, register a listener for the event fired after delivery. It receives the text with the channel prefix and template formatting removed.

```java
import me.vetustus.server.simplechat.api.event.GlobalChatCallback;

Runnable unsubscribe = GlobalChatCallback.EVENT.register((sender, text) ->
        bridge.enqueue(sender.getUUID(), text));
```

Here, `bridge` is your add-on’s queue. Send network requests off the server thread and call `unsubscribe.run()` when shutting down. Both the original and the final routing must be global. The event excludes cancelled, hidden, and filtered messages, as well as local and world chat.

On Fabric and Quilt 1.19.1 or later with Fabric Message API installed, SimpleChat also sends the final unsigned global text to `ServerMessageEvents.CHAT_MESSAGE`. Subscribe through one interface to avoid duplicates. `PlayerChatCallback` and `ALLOW_CHAT_MESSAGE` are moderation hooks that see incoming text before delivery. Bridges that read those hooks, packets, or logs directly need their own channel filtering.

Minecraft still validates incoming chat packets. SimpleChat delivers the formatted result as a server message without the player's signature. The original signed text is kept out of local and world chat broadcasts.

## Custom placeholders

```java
import me.vetustus.server.simplechat.api.Placeholders;

Runnable remove = Placeholders.register("my_mod:rank", player -> "VIP");
```

Add `%my_mod:rank%` to a message template in `config/simplechat.json` and run `/simplechat`. Call `remove.run()` to unregister. Register keys without the percent signs. Use lowercase Latin letters, digits, or the characters `_`, `.`, `/`, and `-`. A single colon can separate a namespace from the key. Duplicate registrations, attempts to replace built-in keys, and invalid names throw `IllegalArgumentException`.

A callback’s output is inserted as plain text in a single pass. A return value of `null` inserts an empty string. A callback runs once per template even if the same key appears multiple times.

| Template key | Source |
| --- | --- |
| `%player%`, `%player:name%` | Sender’s name. The `nickname_click_action` applies here |
| `%message%` | Message text after the channel prefix is handled |
| `%ftbteams:team%` | FTB Teams team name, excluding personal teams |
| `%luckperms:primary_group_name%` | Primary LuckPerms group |
| `%luckperms:prefix%`, `%luckperms:suffix%` | LuckPerms user metadata |
| `%namespace:key%`, `%namespace:key argument%` | Extra placeholders from a compatible PB4 Placeholder API installation |

A key registered in SimpleChat takes precedence over a PB4 key of the same name. SimpleChat passes one template token to PB4 at a time and preserves component formatting. LuckPerms and FTB Teams keys have direct fallbacks if PB4 does not resolve them. They expand to empty text when the corresponding provider is absent. Other unknown keys stay visible. The legacy names `%ftbteam%`, `%lp_group%`, `%lp_prefix%`, and `%lp_suffix%` are still recognized.

`LuckPermsIntegration` and `FTBTeamsIntegration` are internal. Use the built-in placeholders or the corresponding mod’s official API.

## Formatting

Templates support color codes `&0`–`&f`, style codes `&k`–`&o`, `&r` for reset, the equivalent `§` codes, and RGB forms such as `&#12ABEF` and `&x&1&2&A&B&E&F`. They also support paired Minecraft color tags such as `<red>…</red>` and `<#12ABEF>…</#12ABEF>`, paired style tags `bold`, `italic`, `underlined`, `strikethrough`, and `obfuscated`, and the standalone `<reset>` tag. The full PB4 tag language is outside this syntax. Older bundled templates used `&` codes.

SimpleChat parses formatting in LuckPerms values and restores the template’s style afterward. Player messages stay plain text. A `§` from a player’s message becomes `&` before insertion so the client leaves it unformatted. Clicking a name fills the chat input without sending it. The click action never expands `%message%`.

## Configuration snapshots

`ConfigStore.current()` returns an immutable `ChatConfig` for routing. A successful `load()` replaces the entire snapshot. If reading or validation fails, the previous settings stay active and the file is preserved. If the file is invalid at the first startup, built-in defaults are used in memory. Migration adds missing settings, preserves unknown fields, and saves the original as `simplechat.json.<id>.bak`.

`getRadius()` returns the radius in blocks. `getChatRange()` returns the squared distance as a `long` to avoid overflow at large radii. Update old code that assigned the result to an `int`.
