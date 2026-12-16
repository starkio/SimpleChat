# SimpleChat Compatibility

Run `python scripts/matrix.py docs` to generate this table from the [compatibility matrix](../versions/matrix.json).
A loader version in the catalog indicates an available profile or Maven artifact.
The release JAR, server startup, and chat behavior are verified separately.

The matrix covers 36 Minecraft releases and 126 targets. fabric — 36, forge — 30, neoforge — 24, quilt — 36.

| Loader | Targets | Build and JAR ✓ | Server ✓ | Two-client chat ✓ |
| --- | ---: | ---: | ---: | ---: |
| fabric | 36 | 36 | 36 | 36 |
| forge | 30 | 30 | 30 | 30 |
| neoforge | 24 | 24 | 24 | 24 |
| quilt | 36 | 36 | 36 | 36 |
| Total | 126 | 126 | 126 | 126 |

Each successful build includes core tests and tests against the game classes. The server check exercises `/simplechat`. The chat check uses two local profiles without client mods or online Microsoft authentication. [Verification steps](DEVELOPMENT.md#verifying-a-release-jar).

## Loader Coverage

The Java column is the bytecode target from the Minecraft manifest. See the [development guide](DEVELOPMENT.md) for the JDK that runs Gradle. Minecraft 26.1 and later ship unobfuscated class names. Earlier releases use Mojang mappings.
A dash indicates that SimpleChat has no build for that Minecraft version and loader. The `-beta` suffix denotes a NeoForge beta for a stable Minecraft release.

SimpleChat excludes Minecraft 1.17, 1.19.3, 1.20.2, 1.20.3, 1.20.5, 1.21.2 from its Forge builds.

Run `python scripts/matrix.py check --forge` to verify the pinned Forge versions and coverage outside the exclusion list without modifying the catalog.

| Minecraft | Java | Mappings | Fabric | Forge | NeoForge | Quilt |
|---|---|---|---|---|---|---|
| 26.4 | 25 | unobfuscated | 0.20.1 | 67.0.4 | 26.4.0.33-beta | 0.30.2 |
| 26.3 | 25 | unobfuscated | 0.20.1 | 66.1.11 | 26.3.0.119 | 0.30.2 |
| 26.2 | 25 | unobfuscated | 0.20.1 | 65.1.8 | 26.2.0.95 | 0.30.2 |
| 26.1.2 | 25 | unobfuscated | 0.20.1 | 64.1.6 | 26.1.2.130 | 0.30.2 |
| 26.1.1 | 25 | unobfuscated | 0.20.1 | 63.0.2 | 26.1.1.15-beta | 0.30.2 |
| 26.1 | 25 | unobfuscated | 0.20.1 | 62.0.9 | 26.1.0.19-beta | 0.30.2 |
| 1.21.11 | 21 | mojang | 0.20.1 | 61.2.5 | 21.11.48 | 0.30.2 |
| 1.21.10 | 21 | mojang | 0.20.1 | 60.1.18 | 21.10.64 | 0.30.2 |
| 1.21.9 | 21 | mojang | 0.20.1 | 59.0.5 | 21.9.16-beta | 0.30.2 |
| 1.21.8 | 21 | mojang | 0.20.1 | 58.1.26 | 21.8.57 | 0.30.2 |
| 1.21.7 | 21 | mojang | 0.20.1 | 57.0.3 | 21.7.25-beta | 0.30.2 |
| 1.21.6 | 21 | mojang | 0.20.1 | 56.0.9 | 21.6.20-beta | 0.30.2 |
| 1.21.5 | 21 | mojang | 0.20.1 | 55.1.18 | 21.5.101 | 0.30.2 |
| 1.21.4 | 21 | mojang | 0.20.1 | 54.1.22 | 21.4.161 | 0.30.2 |
| 1.21.3 | 21 | mojang | 0.20.1 | 53.1.16 | 21.3.100 | 0.30.2 |
| 1.21.2 | 21 | mojang | 0.20.1 | — | 21.2.1-beta | 0.30.2 |
| 1.21.1 | 21 | mojang | 0.20.1 | 52.1.21 | 21.1.268 | 0.30.2 |
| 1.21 | 21 | mojang | 0.20.1 | 51.0.33 | 21.0.167 | 0.30.2 |
| 1.20.6 | 21 | mojang | 0.20.1 | 50.2.15 | 20.6.144 | 0.30.2 |
| 1.20.5 | 21 | mojang | 0.20.1 | — | 20.5.21-beta | 0.30.2 |
| 1.20.4 | 17 | mojang | 0.20.1 | 49.2.13 | 20.4.253 | 0.30.2 |
| 1.20.3 | 17 | mojang | 0.20.1 | — | 20.3.8-beta | 0.30.2 |
| 1.20.2 | 17 | mojang | 0.20.1 | — | 20.2.93 | 0.30.2 |
| 1.20.1 | 17 | mojang | 0.20.1 | 47.4.29 | 47.1.106 | 0.30.2 |
| 1.20 | 17 | mojang | 0.20.1 | 46.0.14 | — | 0.30.2 |
| 1.19.4 | 17 | mojang | 0.20.1 | 45.4.5 | — | 0.30.2 |
| 1.19.3 | 17 | mojang | 0.20.1 | — | — | 0.30.2 |
| 1.19.2 | 17 | mojang | 0.20.1 | 43.5.2 | — | 0.30.2 |
| 1.19.1 | 17 | mojang | 0.20.1 | 42.0.9 | — | 0.30.2 |
| 1.19 | 17 | mojang | 0.20.1 | 41.1.0 | — | 0.30.2 |
| 1.18.2 | 17 | mojang | 0.20.1 | 40.3.12 | — | 0.30.2 |
| 1.18.1 | 17 | mojang | 0.20.1 | 39.1.2 | — | 0.30.2 |
| 1.18 | 17 | mojang | 0.20.1 | 38.0.17 | — | 0.30.2 |
| 1.17.1 | 16 | mojang | 0.20.1 | 37.1.1 | — | 0.30.2 |
| 1.17 | 16 | mojang | 0.20.1 | — | — | 0.30.2 |
| 1.16.5 | 8 | mojang | 0.20.1 | 36.2.42 | — | 0.30.2 |

## Checks and Optional Integrations

✓ passed, ✗ failed, · unverified. The JAR, server, and chat checks run without third-party mods. Each integration lists the minimum and latest compatible versions for that target. Counts in parentheses show how many versions passed their two-client test out of all profiles in the catalog. The Together column shows a separate run with the minimum LuckPerms and FTB Teams versions installed together. Files are verified by hash. [Integration guide](INTEGRATIONS.md).

“No profile” means there is no verified set of integration files for the target, so the JAR excludes the adapter. “Incompatible” marks a reproduced failure with specific releases. “No pair” means the combined test does not apply. NeoForge uses the Placeholder API NeoForge port. Quilt also tests PB4 files intended for Fabric. Loader versions and API signatures are checked separately. [Missing checks and limitations](INTEGRATIONS.md#why-a-check-is-missing).

Client requirements are listed per third-party mod release. † denotes Fabric API registry sync, ‡ the Forge `luckperms:update` channel, and § the NeoForge FTB Teams channels. For intermediate versions, check the `client` field in `python scripts/matrix.py integrations <id>`. The Chat column records a vanilla protocol test against a clean server. The clients do not run SimpleChat. A `maven` label means the FTB file was verified separately for that Minecraft version without a matching CurseForge tag.

| Target | JAR | Server | Chat | Status | LuckPerms | FTB Teams | Together | PB4 Placeholder API | Vanish |
|---|---|---|---|---|---|---|---|---|---|
| 1.16.5-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.3.9 (1/1) | ✓ 1605.2.0-build.56 alpha … ✓ 1605.2.3-build.40 (14/14) | ✓ | ✓ 0.1.0 … ✓ 0.3.0 (7/7) | No profile |
| 1.16.5-forge | ✓ | ✓ | ✓ | Functional tests passed | No profile | ✓ 1605.2.0-build.56 alpha … ✓ 1605.2.3-build.40 (14/14) | No pair | No profile | No profile |
| 1.16.5-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.3.9 (1/1) | ✓ 1605.2.0-build.56 alpha … ✓ 1605.2.3-build.40 (14/14) | ✓ | ✓ 0.1.0 … ✓ 0.3.0 (7/7) | No profile |
| 1.17-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.3.84 (1/1) | No profile | No pair | ✓ 1.1.3+1.17.1 (1/1) | No profile |
| 1.17-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.3.84 (1/1) | No profile | No pair | ✓ 1.1.3+1.17.1 (1/1) | No profile |
| 1.17.1-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.3.84 (1/1) | No profile | No pair | ✓ 1.1.3+1.17.1 (1/1) | No profile |
| 1.17.1-forge | ✓ | ✓ | ✓ | Functional tests passed | No profile | No profile | No pair | No profile | No profile |
| 1.17.1-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.3.84 (1/1) | No profile | No pair | ✓ 1.1.3+1.17.1 (1/1) | No profile |
| 1.18-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.3.86 … ✓ 5.4.25 (2/2) | No profile | No pair | ✓ 1.1.3+1.17.1 (1/1) | No profile |
| 1.18-forge | ✓ | ✓ | ✓ | Functional tests passed | No profile | No profile | No pair | No profile | No profile |
| 1.18-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.3.86 … ✓ 5.4.25 (2/2) | No profile | No pair | ✓ 1.1.3+1.17.1 (1/1) | No profile |
| 1.18.1-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.25 (1/1) | ✓ 1801.2.4-build.46 beta … ✓ 1801.2.5-build.48 beta (2/2) | ✓ | ✓ 1.1.3+1.17.1 (1/1) | No profile |
| 1.18.1-forge | ✓ | ✓ | ✓ | Functional tests passed | No profile | ✓ 1801.2.4-build.46 beta … ✓ 1801.2.5-build.48 beta (2/2) | No pair | No profile | No profile |
| 1.18.1-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.25 (1/1) | ✓ 1801.2.4-build.46 beta … ✓ 1801.2.5-build.48 beta (2/2) | ✓ | ✓ 1.1.3+1.17.1 (1/1) | No profile |
| 1.18.2-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.25 (1/1) | ✓ 1802.2.6-build.51 … ✓ 1802.2.11-build.107 (10/10) | ✓ | ✓ 1.1.3+1.17.1 (1/1) | ✓ 1.0.2 … ✓ 1.1.0 (2/2) |
| 1.18.2-forge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.25 beta … ✓ 5.4.26 beta (2/2) | ✓ 1802.2.6-build.51 … ✓ 1802.2.11-build.107 (9/9) | ✓ | No profile | No profile |
| 1.18.2-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.25 (1/1) | ✓ 1802.2.6-build.51 … ✓ 1802.2.11-build.107 (10/10) | ✓ | ✓ 1.1.3+1.17.1 (1/1) | ✓ 1.0.2 … ✓ 1.1.0 (2/2) |
| 1.19-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.28 … ✓ 5.4.36 (2/2) | ✓ 1900.2.7-build.56 … ✓ 1900.2.8-build.59 (2/2) | ✓ | ✓ 2.0.0-beta.7+1.19 beta (1/1) | ✓ 1.0.0+1.19.simplechat.1 backport (1/1) |
| 1.19-forge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.36 … ✓ 5.4.66 (6/6) | ✓ 1900.2.7-build.56 … ✓ 1900.2.8-build.59 (2/2) | ✓ | No profile | No profile |
| 1.19-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.28 … ✓ 5.4.36 (2/2) | ✓ 1900.2.7-build.56 … ✓ 1900.2.8-build.59 (2/2) | ✓ | ✓ 2.0.0-beta.7+1.19 beta (1/1) | ✓ 1.0.0+1.19.simplechat.1 backport (1/1) |
| 1.19.1-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.46 … ✓ 5.4.66 (5/5) | ✓ 1902.2.9-build.61 (1/1) | ✓ | ✓ 2.0.0-pre.1+1.19.2 beta (1/1) | ✓ 1.0.0 beta … ✓ 1.3.2 (4/4) |
| 1.19.1-forge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.46 … ✓ 5.4.66 (5/5) | ✓ 1900.2.7-build.56 maven … ✓ 1900.2.8-build.59 maven (2/2) | ✓ | No profile | No profile |
| 1.19.1-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.46 … ✓ 5.4.66 (5/5) | ✓ 1902.2.9-build.61 (1/1) | ✓ | ✓ 2.0.0-pre.1+1.19.2 beta (1/1) | ✓ 1.0.0 beta … ✓ 1.3.2 (4/4) |
| 1.19.2-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.46 … ✓ 5.4.66 (5/5) | ✓ 1902.2.9-build.61 … ✓ 1902.2.14-build.123 (6/6) | ✓ | ✓ 2.0.0-pre.1+1.19.2 beta (1/1) | ✓ 1.0.0 beta … ✓ 1.3.2 (4/4) |
| 1.19.2-forge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.46 … ✓ 5.4.66 (5/5) | ✓ 1902.2.9-build.61 … ✓ 1902.2.14-build.123 (6/6) | ✓ | No profile | No profile |
| 1.19.2-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.46 … ✓ 5.4.66 (5/5) | ✓ 1902.2.9-build.61 … ✓ 1902.2.14-build.123 (6/6) | ✓ | ✓ 2.0.0-pre.1+1.19.2 beta (1/1) | ✓ 1.0.0 beta … ✓ 1.3.2 (4/4) |
| 1.19.3-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.57 … ✓ 5.4.66 (4/4) | ✓ 1902.2.14-build.123 maven … ✓ 1903.3.1-build.102 maven (2/2) | ✓ | ✓ 2.0.0-rc.1+1.19.3 beta … ✓ 2.1.1+1.19.4 (2/2) | ✓ 1.2.0 … ✓ 1.4.0+1.19.3 (5/5) |
| 1.19.3-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.57 … ✓ 5.4.66 (4/4) | ✓ 1902.2.14-build.123 maven … ✓ 1903.3.1-build.102 maven (2/2) | ✓ | ✓ 2.0.0-rc.1+1.19.3 beta … ✓ 2.1.1+1.19.4 (2/2) | ✓ 1.2.0 … ✓ 1.4.0+1.19.3 (5/5) |
| 1.19.4-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.65 … ✓ 5.4.66 (2/2) | ✓ 1903.3.1-build.102 maven … ✓ 1904.3.2-build.108 maven (3/3) | ✓ | ✓ 2.1.0+1.19.4 … ✓ 2.1.1+1.19.4 (2/2) | ✓ 1.4.0+1.19.4 … ✓ 1.4.1+1.19.4 (2/2) |
| 1.19.4-forge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.66 (1/1) | ✓ 1903.3.1-build.102 maven … ✓ 1904.3.2-build.108 maven (3/3) | ✓ | No profile | No profile |
| 1.19.4-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.65 … ✓ 5.4.66 (2/2) | ✓ 1903.3.1-build.102 maven … ✓ 1904.3.2-build.108 maven (3/3) | ✓ | ✓ 2.1.0+1.19.4 … ✓ 2.1.1+1.19.4 (2/2) | ✓ 1.4.0+1.19.4 … ✓ 1.4.1+1.19.4 (2/2) |
| 1.20-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.83 … ✓ 5.4.102 (3/3) | ✓ 2000.1.1-build.110 maven (1/1) | ✓ | ✓ 2.1.1+1.20 (1/1) | ✓ 1.4.2+1.20 … ✓ 1.5.5+1.20.1 (4/4) |
| 1.20-forge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.88 … ✓ 5.4.102 (2/2) | ✓ 2000.1.1-build.109 maven … ✓ 2000.1.1-build.110 maven (2/2) | ✓ | No profile | No profile |
| 1.20-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.83 … ✓ 5.4.102 (3/3) | ✓ 2000.1.1-build.110 maven (1/1) | ✓ | ✓ 2.1.1+1.20 (1/1) | ✓ 1.4.2+1.20 … ✓ 1.5.5+1.20.1 (4/4) |
| 1.20.1-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.88 … ✓ 5.4.102 (2/2) | ✓ 2001.1.1-build.1 alpha … ✓ 2001.3.2 (8/8) | ✓ | ✓ 2.1.1+1.20 … ✓ 2.1.4+1.20.1 (4/4) | ✓ 1.4.2+1.20 … ✓ 1.5.5+1.20.1 (4/4) |
| 1.20.1-forge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.88 … ✓ 5.4.102 (2/2) | ✓ 2001.1.1-build.1 alpha … ✓ 2001.3.2 (8/8) | ✓ | No profile | No profile |
| 1.20.1-neoforge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.88 … ✓ 5.4.102 (2/2) | ✓ 2001.1.1-build.1 alpha … ✓ 2001.3.2 (8/8) | ✓ | No profile | No profile |
| 1.20.1-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.88 … ✓ 5.4.102 (2/2) | ✓ 2001.1.1-build.1 alpha … ✓ 2001.3.2 (8/8) | ✓ | ✓ 2.1.1+1.20 … ✓ 2.1.4+1.20.1 (4/4) | ✓ 1.4.2+1.20 … ✓ 1.5.5+1.20.1 (4/4) |
| 1.20.2-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.109 (1/1) | ✓ 2001.3.2 maven (1/1) | ✓ | ✓ 2.2.0+1.20.2 … ✓ 2.2.1+1.20.2 (2/2) | ✓ 1.4.2+1.20.2 … ✓ 1.5.0+1.20.2 (3/3) |
| 1.20.2-neoforge | ✓ | ✓ | ✓ | Functional tests passed | No profile | No profile | No pair | No profile | No profile |
| 1.20.2-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.109 (1/1) | ✓ 2001.3.2 maven (1/1) | ✓ | ✓ 2.2.0+1.20.2 … ✓ 2.2.1+1.20.2 (2/2) | ✓ 1.4.2+1.20.2 … ✓ 1.5.0+1.20.2 (3/3) |
| 1.20.3-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.113 (1/1) | ✓ 2004.1.2 maven (1/1) | ✓ | ✓ 2.3.0+1.20.3 … ✓ 2.4.0-pre.3+1.20.4 (2/2) | ✓ 1.5.0+1.20.3-rc1 … ✓ 1.5.4+1.20.4 (4/4) |
| 1.20.3-neoforge | ✓ | ✓ | ✓ | Functional tests passed | No profile | No profile | No pair | No profile | No profile |
| 1.20.3-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.113 (1/1) | ✓ 2004.1.2 maven (1/1) | ✓ | ✓ 2.3.0+1.20.3 … ✓ 2.4.0-pre.3+1.20.4 (2/2) | ✓ 1.5.0+1.20.3-rc1 … ✓ 1.5.4+1.20.4 (4/4) |
| 1.20.4-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.113 (1/1) | ✓ 2004.1.2 beta (1/1) | ✓ | ✓ 2.3.0+1.20.3 … ✓ 2.4.0-pre.3+1.20.4 (3/3) | ✓ 1.5.0+1.20.3-rc1 … ✓ 1.5.4+1.20.4 (4/4) |
| 1.20.4-forge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.112 … ✓ 5.4.113 (2/2) | ✓ 2004.1.2 beta (1/1) | ✓ | No profile | No profile |
| 1.20.4-neoforge | ✓ | ✓ | ✓ | Functional tests passed | No profile | ✓ 2004.1.2 beta (1/1) | No pair | No profile | No profile |
| 1.20.4-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.113 (1/1) | ✓ 2004.1.2 beta (1/1) | ✓ | ✓ 2.3.0+1.20.3 … ✓ 2.4.0-pre.3+1.20.4 (3/3) | ✓ 1.5.0+1.20.3-rc1 … ✓ 1.5.4+1.20.4 (4/4) |
| 1.20.5-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.123 … ✓ 5.4.125 (2/2) | ✓ 2004.1.2 maven (1/1) | ✓ | ✓ 2.4.0-pre.1+1.20.5 (1/1) | ✓ 1.5.4+1.20.5 (1/1) |
| 1.20.5-neoforge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.149 … ✓ 5.4.150 (2/2) | No profile | No pair | No profile | No profile |
| 1.20.5-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.123 … ✓ 5.4.125 (2/2) | ✓ 2004.1.2 maven (1/1) | ✓ | ✓ 2.4.0-pre.1+1.20.5 (1/1) | ✓ 1.5.4+1.20.5 (1/1) |
| 1.20.6-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.125 (1/1) | ✓ 2006.1.0 beta (1/1) | ✓ | ✓ 2.4.0-pre.1+1.20.5 (1/1) | ✓ 1.5.4+1.20.5 … ✓ 1.5.5+1.20.6 (2/2) |
| 1.20.6-forge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.128 (1/1) | No profile | No pair | No profile | No profile |
| 1.20.6-neoforge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.149 … ✓ 5.4.150 (2/2) | ✓ 2006.1.0 beta § (1/1) | ✓ | No profile | No profile |
| 1.20.6-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.125 (1/1) | ✓ 2006.1.0 beta (1/1) | ✓ | ✓ 2.4.0-pre.1+1.20.5 (1/1) | ✓ 1.5.4+1.20.5 … ✓ 1.5.5+1.20.6 (2/2) |
| 1.21-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.133 … ✓ 5.4.140 (3/3) | ✓ 2100.1.0 beta (1/1) | ✓ | ✓ 2.4.0-pre.2+1.21 … ✓ 2.4.2+1.21 (4/4) | ✓ 1.5.5+1.21 … ✓ 1.6.17+1.21.1 (19/19) |
| 1.21-forge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.133 ‡ … ✓ 5.4.140 ‡ (3/3) | No profile | No pair | No profile | No profile |
| 1.21-neoforge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.139 … ✓ 5.4.140 (2/2) | ✓ 2100.1.0 beta § (1/1) | ✓ | No profile | No profile |
| 1.21-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.133 … ✓ 5.4.140 (3/3) | ✓ 2100.1.0 beta (1/1) | ✓ | ✓ 2.4.0-pre.2+1.21 … ✓ 2.4.2+1.21 (4/4) | ✓ 1.5.5+1.21 … ✓ 1.6.16+1.21.1 (18/18) |
| 1.21.1-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.139 … ✓ 5.4.140 (2/2) | ✓ 2100.1.0 beta … ✓ 2101.1.12 (14/14) | ✓ | ✓ 2.4.1+1.21 … ✓ 2.4.2+1.21 (2/2) | ✓ 1.5.6+1.21 … ✓ 1.6.17+1.21.1 (21/21) |
| 1.21.1-forge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.139 ‡ … ✓ 5.4.140 ‡ (2/2) | No profile | No pair | No profile | No profile |
| 1.21.1-neoforge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.139 … ✓ 5.4.140 (2/2) | ✓ 2100.1.0 beta § … ✓ 2101.1.12 (14/14) | ✓ | No profile | No profile |
| 1.21.1-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.139 … ✓ 5.4.140 (2/2) | ✓ 2100.1.0 beta … ✓ 2101.1.12 (14/14) | ✓ | ✓ 2.4.1+1.21 … ✓ 2.4.2+1.21 (2/2) | ✓ 1.5.6+1.21 … ✓ 1.6.16+1.21.1 (20/20) |
| 1.21.2-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.145 (1/1) | ✓ 2101.1.12 maven (1/1) | ✓ | ✓ 2.5.0+1.21.2 … ✓ 2.5.2+1.21.3 (2/2) | ✓ 1.5.8+1.21.3 … ✓ 1.5.9+1.21.3 (2/2) |
| 1.21.2-neoforge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.145 … ✓ 5.4.149 (2/2) | No profile | No pair | No profile | No profile |
| 1.21.2-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.145 (1/1) | ✓ 2101.1.12 maven (1/1) | ✓ | ✓ 2.5.0+1.21.2 … ✓ 2.5.2+1.21.3 (2/2) | ✓ 1.5.8+1.21.3 … ✓ 1.5.9+1.21.3 (2/2) |
| 1.21.3-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.145 (1/1) | No profile | No pair | ✓ 2.5.0+1.21.2 … ✓ 2.5.2+1.21.3 (3/3) | ✓ 1.5.8+1.21.3 … ✓ 1.5.9+1.21.3 (2/2) |
| 1.21.3-forge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.145 ‡ (1/1) | No profile | No pair | No profile | No profile |
| 1.21.3-neoforge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.145 … ✓ 5.4.149 (2/2) | No profile | No pair | No profile | No profile |
| 1.21.3-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.145 (1/1) | No profile | No pair | ✓ 2.5.0+1.21.2 … ✓ 2.5.2+1.21.3 (3/3) | ✓ 1.5.8+1.21.3 … ✓ 1.5.9+1.21.3 (2/2) |
| 1.21.4-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.150 (1/1) | No profile | No pair | ✓ 2.5.1+1.21.3 … ✓ 2.5.2+1.21.3 (2/2) | ✓ 1.5.9+1.21.4 … ✓ 1.6.17+1.21.4 (20/20) |
| 1.21.4-forge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.150 ‡ (1/1) | No profile | No pair | No profile | No profile |
| 1.21.4-neoforge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.158 (1/1) | No profile | No pair | No profile | No profile |
| 1.21.4-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.150 (1/1) | No profile | No pair | ✓ 2.5.1+1.21.3 … ✓ 2.5.2+1.21.3 (2/2) | ✓ 1.5.9+1.21.4 … ✓ 1.6.16+1.21.4 (19/19) |
| 1.21.5-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.158 … ✓ 5.5.4 (3/3) | No profile | No pair | ✓ 2.6.1+1.21.5 … ✓ 2.6.4+1.21.5 (4/4) | ✓ 1.5.13+1.21.5 … ✓ 1.6.17+1.21.5 (20/20) |
| 1.21.5-forge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.158 … ✓ 5.5.4 (3/3) | No profile | No pair | No profile | No profile |
| 1.21.5-neoforge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.0 (1/1) | No profile | No pair | No profile | No profile |
| 1.21.5-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.4.158 … ✓ 5.5.4 (3/3) | No profile | No pair | ✓ 2.6.1+1.21.5 … ✓ 2.6.4+1.21.5 (4/4) | ✓ 1.5.13+1.21.5 … ✓ 1.6.16+1.21.5 (19/19) |
| 1.21.6-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.8 … ✓ 5.5.10 (3/3) | No profile | No pair | ✓ 2.7.0+1.21.6 … ✓ 2.7.2+1.21.8 (3/3) | ✓ 1.5.18+1.21.6-rc1 … ✓ 1.6.17+1.21.8 (18/18) |
| 1.21.6-forge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.8 … ✓ 5.5.10 (3/3) | No profile | No pair | No profile | No profile |
| 1.21.6-neoforge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.8 … ✓ 5.5.10 (3/3) | No profile | No pair | No profile | No profile |
| 1.21.6-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.8 … ✓ 5.5.10 (3/3) | No profile | No pair | ✓ 2.7.0+1.21.6 … ✓ 2.7.2+1.21.8 (3/3) | ✓ 1.5.18+1.21.6-rc1 … ✓ 1.6.16+1.21.8 (17/17) |
| 1.21.7-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.9 … ✓ 5.5.10 (2/2) | No profile | No pair | ✓ 2.7.1+1.21.6 … ✓ 2.7.2+1.21.8 (2/2) | ✓ 1.5.18+1.21.6-rc1 … ✓ 1.6.17+1.21.8 (18/18) |
| 1.21.7-forge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.9 … ✓ 5.5.10 (2/2) | No profile | No pair | No profile | No profile |
| 1.21.7-neoforge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.9 … ✓ 5.5.10 (2/2) | No profile | No pair | No profile | No profile |
| 1.21.7-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.9 … ✓ 5.5.10 (2/2) | No profile | No pair | ✓ 2.7.1+1.21.6 … ✓ 2.7.2+1.21.8 (2/2) | ✓ 1.5.18+1.21.6-rc1 … ✓ 1.6.16+1.21.8 (17/17) |
| 1.21.8-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.10 (1/1) | No profile | No pair | ✓ 2.7.1+1.21.6 … ✓ 2.7.2+1.21.8 (2/2) | ✓ 1.5.18+1.21.6-rc1 … ✓ 1.6.17+1.21.8 (18/18) |
| 1.21.8-forge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.10 (1/1) | No profile | No pair | No profile | No profile |
| 1.21.8-neoforge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.10 (1/1) | No profile | No pair | No profile | No profile |
| 1.21.8-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.10 (1/1) | No profile | No pair | ✓ 2.7.1+1.21.6 … ✓ 2.7.2+1.21.8 (2/2) | ✓ 1.5.18+1.21.6-rc1 … ✓ 1.6.16+1.21.8 (17/17) |
| 1.21.9-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.15 … ✓ 5.5.17 (2/2) | No profile | No pair | ✓ 2.8.0+1.21.9 … ✓ 2.8.1+1.21.10 (2/2) | ✓ 1.6.1+1.21.9-rc1 … ✓ 1.6.17+1.21.9 (14/14) |
| 1.21.9-forge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.16 … ✓ 5.5.17 (2/2) | No profile | No pair | No profile | No profile |
| 1.21.9-neoforge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.15 … ✓ 5.5.17 (2/2) | No profile | No pair | No profile | No profile |
| 1.21.9-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.15 … ✓ 5.5.17 (2/2) | No profile | No pair | ✓ 2.8.0+1.21.9 … ✓ 2.8.1+1.21.10 (2/2) | ✓ 1.6.1+1.21.9-rc1 … ✓ 1.6.16+1.21.9 (13/13) |
| 1.21.10-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.17 (1/1) | No profile | No pair | ✓ 2.8.0+1.21.9 … ✓ 2.8.2+1.21.10 (3/3) | ✓ 1.6.1+1.21.10 … ✓ 1.6.17+1.21.10 (14/14) |
| 1.21.10-forge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.17 (1/1) | No profile | No pair | No profile | No profile |
| 1.21.10-neoforge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.17 (1/1) | No profile | No pair | No profile | No profile |
| 1.21.10-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.17 (1/1) | No profile | No pair | ✓ 2.8.0+1.21.9 … ✓ 2.8.2+1.21.10 (3/3) | ✓ 1.6.1+1.21.10 … ✓ 1.6.16+1.21.10 (13/13) |
| 1.21.11-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.21 (1/1) | ✓ 2111.1.0 beta † … ✓ 2111.1.1 beta † (2/2) | ✓ | ✓ 2.8.1+1.21.10 … ✓ 2.8.2+1.21.10 (2/2) | ✓ 1.6.2+1.21.11-rc2 … ✓ 1.6.17+1.21.11 (13/13) |
| 1.21.11-forge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.21 (1/1) | No profile | No pair | No profile | No profile |
| 1.21.11-neoforge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.21 (1/1) | ✓ 2111.1.0 beta … ✓ 2111.1.1 beta (2/2) | ✓ | ✓ 2.9.0+1.21.11+neoforge (1/1) | No profile |
| 1.21.11-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.21 (1/1) | ✓ 2111.1.0 beta † … ✓ 2111.1.1 beta † (2/2) | ✓ | ✓ 2.8.1+1.21.10 … ✓ 2.8.2+1.21.10 (2/2) | ✓ 1.6.2+1.21.11-rc2 … ✓ 1.6.16+1.21.11 (12/12) |
| 26.1-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.42 … ✓ 5.5.85 (5/5) | ✓ 26.1.2.1 beta † … ✓ 26.1.2.5 † (5/5) | ✓ | ✓ 3.0.0-beta.2+26.1 … ✓ 3.0.0+26.1 (2/2) | ✓ 1.6.7+26.1 … ✓ 1.6.17+26.1.2 (9/9) |
| 26.1-forge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.41 … ✓ 5.5.85 (4/4) | No profile | No pair | No profile | No profile |
| 26.1-neoforge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.41 … ✓ 5.5.85 (4/4) | ✓ 26.1.2.1 beta § … ✓ 26.1.2.4 beta § (4/4) | ✓ | ✓ 3.0.0-beta.2+neoforge+26.1 beta … ✓ 3.0.0+26.1+neoforge (2/2) | No profile |
| 26.1-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.42 … ✓ 5.5.85 (5/5) | ✓ 26.1.2.1 beta † … ✓ 26.1.2.5 † (5/5) | ✓ | ✓ 3.0.0-beta.2+26.1 … ✓ 3.0.0+26.1 (2/2) | ✓ 1.6.7+26.1 … ✓ 1.6.16+26.1.2 (8/8) |
| 26.1.1-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.42 … ✓ 5.5.85 (5/5) | ✓ 26.1.2.1 beta † … ✓ 26.1.2.5 † (5/5) | ✓ | ✓ 3.0.0-beta.2+26.1 … ✓ 3.0.0+26.1 (2/2) | ✓ 1.6.7+26.1 … ✓ 1.6.17+26.1.2 (9/9) |
| 26.1.1-forge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.41 … ✓ 5.5.85 (4/4) | No profile | No pair | No profile | No profile |
| 26.1.1-neoforge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.41 … ✓ 5.5.85 (4/4) | ✓ 26.1.2.1 beta § … ✓ 26.1.2.4 beta § (4/4) | ✓ | ✓ 3.0.0-beta.2+neoforge+26.1 beta … ✓ 3.0.0+26.1+neoforge (2/2) | No profile |
| 26.1.1-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.42 … ✓ 5.5.85 (5/5) | ✓ 26.1.2.1 beta † … ✓ 26.1.2.5 † (5/5) | ✓ | ✓ 3.0.0-beta.2+26.1 … ✓ 3.0.0+26.1 (2/2) | ✓ 1.6.7+26.1 … ✓ 1.6.16+26.1.2 (8/8) |
| 26.1.2-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.42 … ✓ 5.5.85 (5/5) | ✓ 26.1.2.1 beta † … ✓ 26.1.2.5 † (5/5) | ✓ | ✓ 3.0.0-beta.2+26.1 … ✓ 3.0.0+26.1 (2/2) | ✓ 1.6.7+26.1 … ✓ 1.6.17+26.1.2 (9/9) |
| 26.1.2-forge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.41 … ✓ 5.5.85 (4/4) | No profile | No pair | No profile | No profile |
| 26.1.2-neoforge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.41 … ✓ 5.5.85 (4/4) | ✓ 26.1.2.1 beta § … ✓ 26.1.2.5 § (5/5) | ✓ | ✓ 3.0.0+26.1+neoforge (1/1) | No profile |
| 26.1.2-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.42 … ✓ 5.5.85 (5/5) | ✓ 26.1.2.1 beta † … ✓ 26.1.2.5 † (5/5) | ✓ | ✓ 3.0.0-beta.2+26.1 … ✓ 3.0.0+26.1 (2/2) | ✓ 1.6.7+26.1 … ✓ 1.6.16+26.1.2 (8/8) |
| 26.2-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.57 … ✓ 5.5.85 (2/2) | ✓ 26.1.2.1 maven † … ✓ 26.1.2.5 maven † (5/5) | ✓ | ✓ 3.1.0-beta.1+26.2 (1/1) | ✓ 1.6.10+26.2-rc-2 … ✓ 1.6.17+26.2 (7/7) |
| 26.2-forge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.57 … ✓ 5.5.85 (2/2) | No profile | No pair | No profile | No profile |
| 26.2-neoforge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.57 … ✓ 5.5.85 (2/2) | ✓ 26.1.2.2 maven § … ✓ 26.1.2.5 maven § (4/4) | ✓ | ✓ 3.1.0-beta.1+26.2+neoforge (1/1) | No profile |
| 26.2-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.57 … ✓ 5.5.85 (2/2) | ✓ 26.1.2.1 maven † … ✓ 26.1.2.5 maven † (5/5) | ✓ | ✓ 3.1.0-beta.1+26.2 (1/1) | ✓ 1.6.10+26.2-rc-2 … ✓ 1.6.16+26.2 (6/6) |
| 26.4-quilt | ✓ | ✓ | ✓ | Functional tests passed | No profile | No profile | No pair | ✓ 3.3.0+26.4 (1/1) | No profile |
| 26.3-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.85 (1/1) | ✓ 26.1.2.5 maven (1/1) | ✓ | ✓ 3.2.0+26.3 (1/1) | ✓ 1.6.15+26.3 … ✓ 1.6.17+26.3 (3/3) |
| 26.3-forge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.85 (1/1) | No profile | No pair | No profile | No profile |
| 26.3-neoforge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.87 (1/1) | ✓ 26.1.2.5 maven (1/1) | ✓ | ✓ 3.2.0+26.3+neoforge (1/1) | No profile |
| 26.3-quilt | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.85 (1/1) | ✓ 26.1.2.5 maven (1/1) | ✓ | ✓ 3.2.0+26.3 (1/1) | ✓ 1.6.15+26.3 … ✓ 1.6.16+26.3 (2/2) |
| 26.4-fabric | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.95 (1/1) | ✓ 26.1.2.5 maven (1/1) | ✓ | ✓ 3.3.0+26.4 (1/1) | ✓ 1.6.17+26.4-rc-1 (1/1) |
| 26.4-forge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.95 (1/1) | No profile | No pair | No profile | No profile |
| 26.4-neoforge | ✓ | ✓ | ✓ | Functional tests passed | ✓ 5.5.95 (1/1) | ✓ 26.1.2.5 maven (1/1) | ✓ | ✓ 3.3.0+26.4+neoforge (1/1) | No profile |

## Sources

- [mojang](https://piston-meta.mojang.com/mc/game/version_manifest_v2.json)
- [forge](https://maven.minecraftforge.net/net/minecraftforge/forge/maven-metadata.xml)
- [forge-promotions](https://files.minecraftforge.net/net/minecraftforge/forge/promotions_slim.json)
- [neo](https://maven.neoforged.net/releases/net/neoforged/neoforge/maven-metadata.xml)
- [neo-legacy](https://maven.neoforged.net/releases/net/neoforged/forge/maven-metadata.xml)
- [luckperms](https://api.modrinth.com/v2/project/Vebnzrzj/version)
- [placeholder-neoforge](https://api.modrinth.com/v2/project/DId6OAYY/version)
- [placeholder](https://api.modrinth.com/v2/project/eXts2L7r/version)
- [vanish](https://api.modrinth.com/v2/project/UL4bJFDY/version)
- [fabric-game](https://meta.fabricmc.net/v2/versions/game)
- [fabric-loader](https://meta.fabricmc.net/v2/versions/loader)
- [quilt-game](https://meta.quiltmc.org/v3/versions/game)
- [quilt-loader](https://meta.quiltmc.org/v3/versions/loader)
- [ftb-fabric](https://maven.ftb.dev/releases/dev/ftb/mods/ftb-teams-fabric/maven-metadata.xml)
- [ftb-forge](https://maven.ftb.dev/releases/dev/ftb/mods/ftb-teams-forge/maven-metadata.xml)
- [ftb-neoforge](https://maven.ftb.dev/releases/dev/ftb/mods/ftb-teams-neoforge/maven-metadata.xml)
