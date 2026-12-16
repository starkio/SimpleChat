# Optional integrations

SimpleChat runs without other mods. Check your Minecraft and loader combination before installing an integration. Install its required dependencies and check whether it also needs anything on clients. [Compatibility table](COMPATIBILITY.md#checks-and-optional-integrations)

## LuckPerms

Use `%luckperms:prefix%`, `%luckperms:suffix%`, or `%luckperms:primary_group_name%` in a chat format. Grant channel and command permissions independently. For example, `/lp group helper permission set simplechat.clear true` grants chat clearing. [Permission list](../README.md#commands-and-permissions) · [LuckPerms downloads](https://luckperms.net/download)

## FTB Teams

Use `%ftbteams:team%` to show the sender's team name. Personal teams expand to an empty string. Some FTB Teams builds require client files. Check the notes in the compatibility table for the exact version. [FTB Teams](https://github.com/FTBTeam/FTB-Teams)

## PB4 Placeholder API

Install a matching version of [Text Placeholder API](https://modrinth.com/mod/placeholder-api) for Fabric or Quilt, or the [NeoForge port](https://modrinth.com/mod/placeholder-api-neoforge). Then add placeholders such as `%server:online%` to a chat format. Only server-configured templates send placeholders to the provider. [API and formatting](API.md)

## Vanish

With a supported version of Vanish installed, delivery respects sender visibility and Vanish's chat settings. A hidden observer does not count as a nearby recipient. Messages from hidden senders stay out of the bridge event. Minecraft 1.19 on Fabric and Quilt needs the separate backport built with `python scripts/vanish119.py` and Fabric API `0.58.0+1.19`. [Vanish](https://modrinth.com/mod/vanish)

## Discord bridges

Bridges can subscribe to `GlobalChatCallback` to receive eligible global messages after delivery. Fabric Message API also offers a global-chat hook on supported builds. [Discord bridge API](API.md#discord-bridges)

## How minimum versions are chosen

The integration catalog pins files by SHA-1 and checks their Minecraft and loader metadata, dependencies, and API. If a target has no supported profile for a provider, its JAR omits that adapter. To list exact files and requirements for a target, run the following command.

```sh
python scripts/matrix.py integrations 1.20.1-fabric --versions minimum
```

## Why a check is missing

The compatibility table distinguishes missing profiles, incompatible builds, and versions with no recorded server test. Client requirements shown in the table come from the pinned integration profiles for the matching target.

## Testing integrations on a server

Set the appropriate Java runtime and accept the [Minecraft EULA](https://www.minecraft.net/eula) for the test environment before setting `MINECRAFT_EULA=true`.

```sh
python scripts/integration_smoke.py 1.20.1-fabric --clean
python scripts/integration_smoke.py 1.20.1-fabric --integration luckperms --versions minimum
python scripts/integration_smoke.py 1.20.1-fabric --clean --versions all --resume
```

The default checks the minimum and latest pinned profiles. `--clean` also tests the server without extra mods. `--resume` reuses passed checks only when the JAR and dependency hashes match. Reports are written to `build/reports/integrations/`.
