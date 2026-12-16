## Short description

Local chat for Minecraft servers. Put ! before a message to talk to everyone.

## Project description

You're in the Nether. A ghast just put out your portal. You left your flint and steel at home.

> `anyone got a fire charge?`

Only players within **100 blocks** of you in the Nether see that. If nobody's nearby, SimpleChat tells you.

> `!can someone bring flint and steel?`

Now the whole server sees it, including your friend back at the base.

With **world chat** enabled, `#anyone near the portal?` reaches everyone in the Nether, even a few thousand blocks away.

Click a player's name in chat to start a private reply with `/msg`.

## Running a server?

**Only the server needs SimpleChat.** Pick the file for your Minecraft version and loader (Fabric, Forge, NeoForge or Quilt) and drop it in the server's `mods` folder. For singleplayer, put it in your instance's `mods` folder instead.

Start the server once, then open `config/simplechat.json`.

- Change `chat_range` to set the local radius in blocks.
- Set `enable_world_chat` to `true` to turn on `#` for dimension-wide chat. It's off by default.
- Set `default_chat` to `"global"` if you want everyone to see regular messages without the `!`.

Each channel has its own format. For a gray `[Local]` tag before the player's name, use this value for `local_chat_format`.

```json
"&7[Local] &r%player%&7: &f%message%"
```

Save the file and run `/simplechat reload`. If you missed a comma, the old settings stay in effect while you fix it.

## Optional mods

If you already use [LuckPerms](https://modrinth.com/mod/luckperms) or [FTB Teams](https://github.com/FTBTeam/FTB-Teams), the default chat format picks up prefixes and team names automatically.

[Text Placeholder API](https://modrinth.com/mod/placeholder-api) and its [NeoForge port](https://modrinth.com/mod/placeholder-api-neoforge) let you use placeholders from other mods. With [Vanish](https://modrinth.com/mod/vanish), only players who can see a hidden sender can see their messages.

[Check which integrations work on your server](https://github.com/starkio/SimpleChat/blob/v2.0.0/docs/INTEGRATIONS.md)

---

[Source](https://github.com/starkio/SimpleChat) · [Report a bug](https://github.com/starkio/SimpleChat/issues) · [MIT license](https://github.com/starkio/SimpleChat/blob/v2.0.0/LICENSE)
