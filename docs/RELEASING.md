# Releasing SimpleChat

The mod version is `mod_version` in [gradle.properties](../gradle.properties). [versions/matrix.json](../versions/matrix.json) defines the files for a full release. Set up Java, Python, and the test environment according to the [development guide](DEVELOPMENT.md).

## Verify the candidate

```sh
./gradlew buildAndCollect
./gradlew verifyRelease
```

`python scripts/release.py dry-run` verifies existing JARs offline. Use `--target <id>` to check a single build or `--minecraft 1.20.1,1.21.6` to check all loaders for those game versions. Verification checks archive contents and SHA-256, then writes `CHANGELOG.md`, `SHA256SUMS`, and `plan.json` in `build/release/`. The `modrinth/` subdirectory contains the generated notes for each version.

Inspect the `verified-release` artifact from the candidate’s GitHub Actions run. The workflow requires matching build, server, chat, and integration results for the JARs being published. With server tests enabled, CI checks the minimum and latest supported integration builds and runs two vanilla clients. Some targets also require intermediate versions due to version-specific fixes. Use [the integration guide](INTEGRATIONS.md) to reproduce an individual check.

## Publish to GitHub and Modrinth

In **Settings → Secrets and variables → Actions**, configure the following.

| Setting | Purpose |
| --- | --- |
| `MINECRAFT_EULA` | Set to `true` after accepting the [Minecraft EULA](https://www.minecraft.net/eula) for the CI test environment |
| `PUB_MODRINTH_TOKEN` | Secret with permission to create versions for project `O2DN3m2D` |
| `PUB_MODS_ENABLE` | Set to `true` when the owner authorizes publication |
| `PUB_CURSEFORGE_PROJECT_ID` | Leave empty for a GitHub and Modrinth release |

Review the release notes in `docs/releases/<mod-version>.md`. The optional `<!-- release-copy: draft -->` marker blocks publication. The Modrinth project description is managed on Modrinth.

Push a tag such as `v2.0.0` on the verified commit after approval. The workflow repeats verification, creates a draft GitHub Release, publishes the corresponding versions on Modrinth, then publishes the GitHub Release. If uploads partially succeed, check the draft and the upload IDs in the logs before retrying missing files. Keep the existing tag and successful uploads.

## Release only selected Minecraft versions

Add a file such as `docs/releases/2.0.1.json` with `{"minecraft": ["26.1", "1.21.6"]}`. Tag `v2.0.1` selects all supported loaders for those game versions. A tag such as `v2.0.0+mc26.5` adds all loaders for Minecraft `26.5` to SimpleChat `2.0.0` without a scope file. The Modrinth version keeps the mod’s version number.
