# Development

Install Git, Python 3.10+, and JDK 25. Run Gradle through the wrapper. Install the target toolchain shown in the [compatibility table](COMPATIBILITY.md), or JDK 17 for targets older than Java 17. Forge 1.20.4 needs JDK 17.0.7 or later within Java 17 to recompile Minecraft, plus JDK 8 for Forge Renamer.

```sh
python scripts/matrix.py check
python -m unittest discover -s scripts -p 'test_*.py'
./gradlew test
./gradlew buildAndCollect -Ptarget=1.20.1-fabric
```

In PowerShell, use `.\gradlew.bat` and quote arguments such as `'-Ptarget=1.20.1-fabric'`. Use `-Pminecraft=1.20.1` to build every loader for that version. Omitting both selectors builds the full matrix. JARs go to `dist/`.

## Source and build layout

- `src/main/java` holds the shared sources. Stonecutter generates sources for the selected target from this tree. The baseline in `.sc_active_version` is Fabric 1.20.1. Edit shared sources rather than generated files in `versions/<id>/`.
- `platform/` contains loader entry points, `compat/` handles Minecraft API differences, and `chat/`, `config/`, and `formatting/` hold the shared logic.
- [versions/matrix.json](../versions/matrix.json) defines the targets and integration profiles. `settings.gradle.kts` selects the loader build script. `build-logic/artifact.py` generates loader metadata and validates the packaged JAR.
- For a new game or loader, pin its coordinates and JDK, check the loader entry point, mixin targets and remapping, and update the matrix. Run `python scripts/matrix.py refresh` and review the diff before building the changed targets. Preserve the active baseline and confirm that a vanilla client can connect to the packaged server mod.
- Dependency update proposals come from `scripts/maintenance.py`. Review the pinned Gradle and plugin updates separately from game support. The Stonecutter template reference and license are in `.upstream/`.
- When updating Stonecutter or Loom Back Compat, update the version pin and JAR checksum in `gradle/ci-plugins.sha256`. CI verifies the JARs before sharing them with matrix jobs.

## Verifying a release JAR

After accepting the [Minecraft EULA](https://www.minecraft.net/eula) for the test environment, set `MINECRAFT_EULA=true` and run the smoke test with the target's Java runtime.

```sh
python scripts/smoke.py 1.20.1-fabric
python scripts/integration_smoke.py 1.20.1-fabric --clean
./gradlew verifyRelease -Ptarget=1.20.1-fabric
```

The smoke test starts a temporary server on loopback. It verifies startup, reload, and chat with two unmodded clients on supported protocols. It uses offline profiles. A successful build, a server startup, and a successful chat test are separate results. Optional integration profiles and commands are in the [integration guide](INTEGRATIONS.md).

Use `./gradlew -Ptarget=1.20.1-fabric :1.20.1-fabric:runServer` for a development server. Its working directory is `versions/1.20.1-fabric/run/`.

Reports live under `build/reports/`. Use `python scripts/matrix.py docs --reports build/reports/compatibility --record` to record verified results for the current JAR hashes. Follow the [release checklist](RELEASING.md) to publish.
