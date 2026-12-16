import hashlib
import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import ftbteams_versions as ftb


class FTBTeamsVersionTests(unittest.TestCase):
    def test_numeric_order_and_exclusive_upper_bound(self):
        self.assertLess(ftb.version_key("1802.2.9-build.88"), ftb.version_key("1802.2.10-build.96"))
        self.assertTrue(ftb.matches("2001.1.5", "[2001.1.2,2001.2.0)"))
        self.assertFalse(ftb.matches("2001.2.0", "[2001.1.2,2001.2.0)"))
        self.assertTrue(ftb.matches("26.1.0.19-beta", "[26.1.0.1-beta,26.2)"))
        self.assertFalse(ftb.matches("26.1.0.19-beta", "[26.1.2.22-beta,27)"))
        self.assertTrue(ftb.matches("1.19.1", "~1.19"))
        self.assertFalse(ftb.matches("1.19", "~1.19.1"))
        self.assertTrue(ftb.matches("0.92.13+1.20.1", ">=0.83.1+1.20.1"))

    def test_published_game_tags_and_release_channels(self):
        files = [
            {"id": 1, "name": "ftb-teams-forge-1902.2.9-build.61.jar",
             "versions": ["1.19.1", "1.19.2", "Forge"], "type": "release", "filesize": 30},
            {"id": 2, "name": "ftb-teams-forge-1902.2.10-build.76.jar",
             "versions": ["1.19.2", "Forge"], "type": "beta", "filesize": 33},
            {"id": 3, "name": "ftb-teams-forge-1902.2.10-build.76.jar",
             "versions": ["1.19.2", "Forge"], "type": "beta", "filesize": 35},
            {"id": 4, "name": "ftb-teams-forge-1902.2.11-build.87.jar",
             "versions": ["1.19.2", "Forge"], "type": "snapshot", "filesize": 60},
        ]
        with patch.object(ftb, "publications", return_value=list(reversed(files))):
            found = ftb.candidates("ftb-teams", "forge", "1.19.2")
            self.assertEqual([f[3] for f in found], ["release", "beta"])
            self.assertEqual(found[1][-1], 35)
            self.assertEqual([f[2] for f in ftb.candidates("ftb-teams", "forge", "1.19.1")],
                             ["1900.2.7-build.56", "1900.2.8-build.59", "1902.2.9-build.61"])
            self.assertEqual(ftb.candidates("ftb-teams", "neoforge", "1.19.2"), [])

    def test_maven_pairs_are_scoped_by_game_and_loader(self):
        with patch.object(ftb, "publications", return_value=[]):
            def versions(game, loader):
                return [(f[2], f[3]) for f in ftb.candidates("ftb-teams", loader, game)]

            self.assertEqual(versions("1.19.3", "forge"), [])
            self.assertEqual(versions("1.19.3", "fabric"),
                             [("1902.2.14-build.123", "maven"), ("1903.3.1-build.102", "maven")])
            self.assertEqual(len(versions("1.19.4", "forge")), 3)
            self.assertEqual(versions("1.20", "fabric"), [("2000.1.1-build.110", "maven")])
            self.assertEqual(len(versions("1.20", "forge")), 2)
            self.assertEqual(versions("1.20", "neoforge"), [])
            self.assertEqual(versions("1.20.1", "fabric"), [])
            self.assertEqual(versions("1.20.2", "fabric"), [("2001.3.2", "maven")])
            self.assertEqual(versions("1.20.3", "fabric"), [("2004.1.2", "maven")])
            self.assertEqual(versions("1.20.5", "fabric"), [("2004.1.2", "maven")])
            self.assertEqual(versions("1.20.3", "forge"), [])
            self.assertEqual(versions("1.20.5", "neoforge"), [])
            self.assertEqual(versions("1.21.2", "fabric"), [("2101.1.12", "maven")])
            self.assertEqual(versions("26.2", "fabric")[0], ("26.1.2.1", "maven"))
            self.assertEqual(versions("26.2", "neoforge"), versions("26.2", "fabric")[1:])
            self.assertEqual(versions("26.3", "fabric"), [("26.1.2.5", "maven")])
            self.assertEqual(versions("26.3", "neoforge"), [("26.1.2.5", "maven")])
            self.assertEqual(versions("26.4", "fabric"), [("26.1.2.5", "maven")])
            self.assertEqual(versions("26.4", "neoforge"), [("26.1.2.5", "maven")])

    def test_forge_1191_requires_legacy_command_registration_and_valid_descriptor(self):
        row = {"id": "1.19.1-forge", "minecraft": "1.19.1", "loader": "forge",
               "loaderVersion": "42.0.9", "java": 17}
        legacy = {"version_number": "5.12.42+forge", "game_versions": ["1.19"], "loaders": ["forge"]}
        tagged = {"version_number": "6.3.56+forge", "game_versions": ["1.19.1"], "loaders": ["forge"]}
        with patch.object(ftb.modrinth, "releases", return_value=[legacy, tagged]), \
                patch.object(ftb.modrinth, "artifact", side_effect=lambda r: {"version": r["version_number"]}), \
                patch.object(ftb.modrinth, "checked_jar"), patch.object(ftb, "inspect") as inspect:
            inspect.return_value = ("architectury", "5.12.42", {"minecraft": "[1.19,)"}, "forge", 17, True)
            self.assertEqual(ftb.architectury(row, ["[5.9.31,)"])["version"], "5.12.42+forge")
            self.assertIsNone(ftb.architectury(row, ["[6.2.43,)"]))
            inspect.return_value = ("architectury", "5.12.42", {"minecraft": "[1.19]"}, "forge", 17, True)
            self.assertIsNone(ftb.architectury(row, []))

    def test_library_uses_timestamped_filename_and_descriptor_version(self):
        digest = "a" * 40
        self.addCleanup(ftb.artifact.cache_clear)
        with patch.object(ftb.matrix, "download", return_value=digest.encode()) as checksum, \
                patch.object(ftb, "fetch", return_value=Path(digest) / "library.jar") as fetch:
            library = ftb.artifact("ftb-library", "forge", "1904.4.1-build.213", "maven", None, None, None)
            name = "ftb-library-forge-1904.4.1-build.213-20230518.071301-1.jar"
            url = f"{ftb.MAVEN}/ftb-library-forge/1904.4.1-build.213-SNAPSHOT/{name}"
            checksum.assert_called_once_with(url + ".sha1")
            fetch.assert_called_once_with(url, name, digest, None)
            self.assertEqual(library["version"], "1904.4.1-build.213")

    def test_explicit_game_and_loader_requirements_override_tags(self):
        descriptor = """
        [[mods]]
        modId="ftbteams"
        version="1902.2.9-build.61"
        [[dependencies.ftbteams]]
        modId="minecraft"
        mandatory = true
        versionRange="[1.19.2,)"
        [[dependencies.ftbteams]]
        modId="forge"
        mandatory=true
        versionRange="[43.1.3,)"
        [[dependencies.ftbteams]]
        modId="jei"
        mandatory=false
        """
        item = {"id": "ftbteams", "version": "1902.2.9-build.61"}
        game = {"id": "1.19.1-forge", "loader": "forge", "minecraft": "1.19.1", "java": 17,
                "loaderVersion": "42.0.9"}
        info = ftb.forge_descriptor(descriptor)
        self.assertNotIn("jei", info[2])
        with patch.object(ftb, "inspect", return_value=(*info, "forge", 17, True)):
            self.assertFalse(ftb.compatible(game, item))
            self.assertFalse(ftb.compatible(dict(game, minecraft="1.19.2"), item))
            self.assertTrue(ftb.compatible(dict(game, minecraft="1.19.2", loaderVersion="43.1.3"), item))

    def test_unsupported_api_and_class_version_are_excluded(self):
        item = {"id": "ftbteams", "version": "1605.2.1-build.20"}
        row = {"id": "1.16.5-forge", "loader": "forge", "minecraft": "1.16.5", "java": 8,
               "loaderVersion": "36.2.42"}
        for java, api in [(17, True), (8, False)]:
            with patch.object(ftb, "inspect", return_value=(item["id"], item["version"], {}, "forge", java, api)):
                self.assertFalse(ftb.compatible(row, item))

    def test_legacy_neoforge_and_quilt_use_compatible_artifacts_only(self):
        self.assertEqual(ftb.platform_for({"id": "1.20.1-neoforge", "loader": "neoforge"}), "forge")
        self.assertEqual(ftb.platform_for({"id": "1.20.4-neoforge", "loader": "neoforge"}), "neoforge")
        self.assertEqual(ftb.platform_for({"id": "1.21.1-quilt", "loader": "quilt"}), "fabric")

    def test_quilt_server_uses_fabric_api_with_the_provided_loader_version(self):
        item = {"id": "fabric-api", "version": "0.92.13+1.20.1"}
        self.addCleanup(ftb.server_api.cache_clear)
        with patch.object(ftb.modrinth, "fabric_loader_provided", return_value="0.19.5"), \
                patch.object(ftb.modrinth, "fabric_api", return_value=item) as select, \
                patch.object(ftb.modrinth, "checked_jar", return_value="api.jar"), \
                patch.object(ftb.modrinth, "api_constraints", return_value={"fabricloader": ">=0.19.5"}):
            self.assertEqual(ftb.server_api("1.20.1", "quilt", "0.30.2", 17), item)
            select.assert_called_once_with("1.20.1", "fabric", row=dict(
                minecraft="1.20.1", loader="fabric", loaderVersion="0.19.5", java=17))
            self.assertIsNone(ftb.server_api("1.20.1", "fabric", "0.19.4", 17))

    def test_teams_needs_the_actual_class_and_matching_method_descriptor(self):
        tag = ftb.LIBRARY + "snbt/OrderedCompoundTag"
        renamed = ftb.LIBRARY + "snbt/SNBTCompoundTag"
        utils = ftb.LIBRARY + "util/TextComponentUtils"
        classes = {renamed: (["net/minecraft/nbt/CompoundTag"], {("<init>", "()V"): 1}),
                   utils: (["java/lang/Object"], {("withLinks", "(Ljava/lang/String;)V"): 9})}
        self.assertFalse(ftb.available(classes, tag, "<init>", "()V"))
        self.assertFalse(ftb.available(classes, renamed, "<init>", "(I)V"))
        self.assertTrue(ftb.available(classes, renamed, "putLong", "(Ljava/lang/String;J)V"))
        self.assertTrue(ftb.available(classes, utils, "withLinks", "(Ljava/lang/String;)V"))
        self.assertFalse(ftb.available(classes, utils, "withLinks", "(I)V"))

    def test_neo_library_mandatory_registrar_requires_a_modded_client(self):
        prefix = ftb.LIBRARY + "neoforge/"
        with tempfile.TemporaryDirectory() as tmp, patch.object(ftb, "CACHE", Path(tmp)):
            for suffix in ("", "optional"):
                name = "library" + suffix + ".jar"
                with zipfile.ZipFile(Path(tmp) / name, "w") as jar:
                    jar.writestr(prefix + "FTBLibraryNeoForge.class", b"registrar" + suffix.encode())
                    jar.writestr(prefix + "platform/networking/NeoNetworkRegistryImpl.class", b"playToClient")
                profile = dict(dependencies=[dict(id="ftblibrary", sha1="", filename=name)])
                for minecraft in ("26.1.2", "26.2"):
                    row = dict(loader="neoforge", minecraft=minecraft)
                    self.assertEqual(ftb.needs_neoforge_client(row, profile), not suffix)
                    self.assertFalse(ftb.needs_neoforge_client(dict(row, loader="fabric"), profile))

    def test_neoforge_login_must_check_the_client_channel(self):
        direct = ("dev/architectury/networking/NetworkManager", "sendToPlayer", "()V")
        helper = (ftb.LIBRARY + "util/NetworkHelper", "sendTo", "()V")
        check = ("net/minecraft/server/network/ServerGamePacketListenerImpl", "hasChannel", "()Z")
        self.addCleanup(ftb.neoforge_sync_supported.cache_clear)
        with patch.object(ftb.zipfile, "ZipFile") as archive, patch.object(ftb, "class_info") as bytecode:
            archive.return_value.__enter__.return_value.namelist.return_value = [
                ftb.LIBRARY + "util/neoforge/NetworkHelperImpl.class"]
            for version, calls, supported in [
                ("2100.1.0", {direct}, False), ("2101.1.4", {direct, helper}, False),
                ("2101.1.5", {helper}, True)
            ]:
                bytecode.return_value = ([], {}, calls)
                self.assertEqual(ftb.neoforge_sync_supported(version, "ftbteams"), supported)
            bytecode.return_value = ([], {}, set())
            self.assertFalse(ftb.neoforge_sync_supported("unchecked", "ftblibrary"))
            bytecode.return_value = ([], {}, {check})
            self.assertTrue(ftb.neoforge_sync_supported("2101.1.7", "ftblibrary"))

    def test_fabric_client_needed_only_for_enforced_registry_sync_with_custom_arguments(self):
        self.addCleanup(ftb.enforces_registry_sync.cache_clear)
        teams = {"sha1": "1", "filename": "teams.jar"}
        api = {"id": "fabric-api", "sha1": "1", "filename": "api.jar"}
        registry = "net/fabricmc/fabric/api/command/v2/ArgumentTypeRegistry"
        with tempfile.TemporaryDirectory() as directory, patch.object(ftb, "CACHE", Path(directory)):
            folder = Path(directory) / "1"
            folder.mkdir()
            with zipfile.ZipFile(folder / "teams.jar", "w") as jar:
                jar.writestr("dev/ftb/mods/ftbteams/fabric/FTBTeamsFabric.class", b"")
            self.assertFalse(ftb.needs_fabric_client(teams, []))
            for marker in (b"", b"areAllRegistriesOptional"):
                sync = io.BytesIO()
                with zipfile.ZipFile(sync, "w") as nested:
                    nested.writestr("net/fabricmc/fabric/impl/registry/sync/RegistrySyncManager.class", marker)
                api["filename"] = f"api-{len(marker)}.jar"
                with zipfile.ZipFile(folder / api["filename"], "w") as jar:
                    jar.writestr("META-INF/jars/fabric-registry-sync-v0-test.jar", sync.getvalue())
                with patch.object(ftb, "class_info", return_value=([], {}, set())) as info:
                    self.assertFalse(ftb.needs_fabric_client(teams, [api]))
                    info.return_value = ([], {}, {(registry, "registerArgumentType", "()V")})
                    self.assertEqual(ftb.needs_fabric_client(teams, [api]), bool(marker))

    def test_older_library_is_used_if_a_newer_release_removed_the_required_class(self):
        row = {"id": "1.16.5-forge", "loader": "forge", "minecraft": "1.16.5"}
        teams = {"id": "ftbteams", "sha1": "1" * 40, "filename": "teams.jar"}
        stable = ("ftb-library", "forge", "1605.3.1-build.56", "release")
        alpha = ("ftb-library", "forge", "1605.3.0-build.67", "alpha")
        files = [{"id": "ftblibrary", "version": spec[2], "sha1": str(n) * 40, "filename": "library.jar"}
                 for n, spec in enumerate([stable, alpha], start=2)]
        with patch.object(ftb, "inspect", return_value=("ftbteams", "", {"ftblibrary": "[1.0.0,)"})), \
                patch.object(ftb, "artifact", side_effect=files), patch.object(ftb, "compatible", return_value=True), \
                patch.object(ftb, "linked", side_effect=[False, True]):
            self.assertEqual(ftb.dependencies(row, teams, [stable, alpha]), [files[1]])

    def test_download_must_match_the_published_checksum(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(ftb, "CACHE", Path(directory)), \
                patch.object(ftb.matrix, "download", return_value=b"tampered"):
            with self.assertRaisesRegex(ValueError, "Checksum"):
                ftb.fetch("https://maven.ftb.dev/release.jar", "release.jar", hashlib.sha1(b"release").hexdigest())
            self.assertEqual(list(Path(directory).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
