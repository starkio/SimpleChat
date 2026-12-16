# SimpleChat 2

Server-side chat for Minecraft Java Edition. Talk to players nearby or start a message with `!` to reach the whole server.

[Modrinth](https://modrinth.com/mod/O2DN3m2D) · [GitHub Releases](https://github.com/starkio/SimpleChat/releases) · [Compatibility](docs/COMPATIBILITY.md) · [Default settings](src/main/resources/simplechat.json)

## Installation

1. Choose the JAR for your Minecraft version and server loader (Fabric, Quilt, Forge, or NeoForge).
2. Stop the server, put the JAR in `mods/`, and restart it. When upgrading, replace the previous JAR.
3. Edit `config/simplechat.json` and run `/simplechat reload`. If the file contains an error, the server keeps using the last working settings.

Players can join a dedicated server without installing the mod. For singleplayer, put the JAR in your client’s `mods/` folder.

## Chat channels

| Example | Channel | Who can see it | Setting |
| --- | --- | --- | --- |
| `Anyone nearby?` | Local | Players within 100 blocks in the same dimension | `enable_local_chat` |
| `!Anyone heading to the End?` | Global | Everyone on the server | `enable_global_chat` |
| `#Has anyone found a fortress?` | World | Everyone in your dimension | `enable_world_chat` |

Local and global chat are enabled by default. To use `#`, set `"enable_world_chat": true`.

## Settings

- `default_chat` selects the channel for messages without a prefix. Choose `local` (default), `global`, or `world`.
- `chat_range` sets the local chat radius in blocks.
- `nickname_click_action` sets what clicking a name puts in the chat input. The default is `"/msg %player% "`.
- `no_players_nearby_text` sets the message shown when nobody nearby receives your local message.

Set either of the last two fields to `""` to turn it off.

## Commands and permissions

| Action | LuckPerms permission | Default |
| --- | --- | --- |
| Reload settings with `/simplechat` or `/simplechat reload` | `simplechat.reload` | Operator level 1+ |
| Clear the visible chat with `/simplechat clear` | `simplechat.clear` | Operator level 2+ |
| Send chat messages | `simplechat.use` | Everyone |
| Send messages in a specific channel | `simplechat.chat.local`, `simplechat.chat.global`, `simplechat.chat.world` | Everyone |

Sending requires both the general permission and the channel permission. An explicit LuckPerms denial also applies to operators. Clearing the chat leaves the client’s history intact.

## Formatting and integrations

Try `&7[Local] &f%player%&7: &f%message%` for `local_chat_format`. Color codes and tags work in templates. Player messages remain plain text. [Formatting reference](docs/API.md#formatting)

LuckPerms, FTB Teams, PB4 Placeholder API, and Vanish are optional. The event for Discord bridges carries eligible global messages only. [Integration guide](docs/INTEGRATIONS.md) · [Discord bridge API](docs/API.md#discord-bridges)

[Build from source](docs/DEVELOPMENT.md) · [API](docs/API.md) · [MIT License](LICENSE)

The build uses [Stonecutter Mod Template](https://github.com/rotgruengelb/stonecutter-mod-template/tree/7fcba22af750ead7c2c520e5b101454ccf239a5f) ([license](.upstream/LICENSE)).
