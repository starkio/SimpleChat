import copy
import hashlib
import io
import json
import os
import tempfile
import unittest
import zipfile
from argparse import Namespace
from pathlib import Path
from unittest.mock import patch

import forge_server
import matrix
import smoke


class CatalogTests(unittest.TestCase):
    def test_forge_shim_uses_only_the_installer_copy(self):
        row = dict(artifact="net.minecraftforge:forge:1.20.3-49.0.2")
        name = "forge-1.20.3-49.0.2-shim.jar"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            installer = root / "installer.jar"
            with zipfile.ZipFile(installer, "w") as archive:
                archive.writestr("maven/net/minecraftforge/forge/1.20.3-49.0.2/" + name, b"shim")
            self.assertEqual(forge_server.install_shim(row, installer, root), name)
            self.assertEqual((root / name).read_bytes(), b"shim")
            self.assertEqual(forge_server.install_shim(row, installer, root), name)
            (root / name).write_bytes(b"unexpected")
            with self.assertRaisesRegex(ValueError, "Unexpected installed shim"):
                forge_server.install_shim(row, installer, root)

    def setUp(self):
        self.catalog = json.loads(matrix.MATRIX.read_bytes())

    def test_all_checked_in_targets_are_pinned(self):
        matrix.validate(self.catalog)
        for row in self.catalog["targets"]:
            self.assertEqual(row["artifact"].split(":")[-1].split("-", 1)[-1]
                             if row["artifact"].split(":")[1] == "forge"
                             else row["artifact"].split(":")[-1], row["loaderVersion"])

    def test_catalog_rejects_gaps_duplicates_invalid_loader_and_dynamic_versions(self):
        changes = [
            lambda rows: rows.pop(),
            lambda rows: rows.append(rows[0]),
            lambda rows: rows[0].update(loader="other"),
            lambda rows: rows[0].update(loaderVersion="0.+"),
            lambda rows: rows[0].update(minecraft="1.21-pre1"),
            lambda rows: rows[0].update(artifact="bad:artifact:1.0.0"),
        ]
        for change in changes:
            with self.subTest(change=change), self.assertRaises(ValueError):
                data = copy.deepcopy(self.catalog)
                change(data["targets"])
                matrix.validate(data)

    def test_select_combination_and_reject_unknown_target(self):
        args = Namespace(minecraft="1.20.1", loader="fabric", id=None, github=False)
        self.assertEqual(matrix.select(self.catalog, args), ["1.20.1-fabric"])
        args.github = True
        self.assertEqual(matrix.select(self.catalog, args)["include"][0]["java"], 17)
        args.id = "1.17.1-forge"
        with self.assertRaises(ValueError):
            matrix.select(self.catalog, args)

    def test_manifest_accepts_only_release_versions(self):
        types = {"1.16.4": "release", "1.16.5": "release", "26.1": "release", "26.1-rc-1": "snapshot",
                 "26.1-pre-1": "snapshot", "26.2": "snapshot", "26.11": "release", "26.2.1": "release"}
        manifest = {"latest": {"release": "26.11"}, "versions": [
            {"id": version, "type": kind, "url": "fixture", "sha1": "fixture"} for version, kind in types.items()]}
        self.assertEqual(list(matrix.releases(manifest)), ["1.16.5", "26.1", "26.2.1", "26.11"])
        manifest["latest"]["release"] = "new-format"
        with self.assertRaises(ValueError):
            matrix.releases(manifest)

    def test_select_versions_without_crossing_game_boundaries(self):
        neo = ["21.1.91", "21.1.123", "21.10.500", "26.1.0.8-beta", "26.1.0.42-beta+snapshot-1",
               "26.1.1.11-beta", "26.1.1.10"]
        self.assertEqual(matrix.neo_version(neo, "1.21.1"), "21.1.123")
        self.assertEqual(matrix.neo_version(neo, "26.1"), "26.1.0.8-beta")
        self.assertEqual(matrix.neo_version(neo, "26.1.1"), "26.1.1.10")
        self.assertIsNone(matrix.neo_version(neo, "26.1.2"))
        forge = ["1.20.1-47.1.8", "1.20.1-47.1.10", "1.20.2-48.1.0", "1.20.1-47.2.0-SNAPSHOT"]
        self.assertIsNone(matrix.forge_version(forge, "1.20"))
        self.assertEqual(matrix.forge_version(forge, "1.20.1", "99.0.1"), "47.1.10")
        self.assertEqual(matrix.meta_loader({"quilt-loader": [{"version": "0.30.2"},
                         {"version": "0.31.0-beta.1"}]}, "quilt"), "0.30.2")

    def test_forge_coverage_detects_new_targets_without_requiring_latest_patch(self):
        data = {"releases": {"1.17": {"unavailable": ["forge"]}, "1.17.1": {"unavailable": []},
                             "1.18": {"unavailable": ["forge"]}},
                "targets": [dict(minecraft="1.17.1", loader="forge", loaderVersion="37.1.0"),
                            dict(minecraft="1.17", loader="fabric", loaderVersion="0.20.1")]}
        published = ["1.17.1-37.1.0", "1.17.1-37.1.1", "1.17-37.0.0-SNAPSHOT"]
        matrix.check_forge_coverage(data, published)
        matrix.check_forge_coverage(data, published + ["1.17-37.0.0"])
        with self.assertRaisesRegex(ValueError, "missing target 1.18-forge"):
            matrix.check_forge_coverage(data, published + ["1.18-38.0.0"])
        with self.assertRaisesRegex(ValueError, "1.17.1-37.1.0 is absent"):
            matrix.check_forge_coverage(data, published[1:])

    def test_refresh_only_allows_removing_explicit_forge_exclusions(self):
        excluded = dict(id="1.19.3-forge", minecraft="1.19.3", loader="forge")
        kept = dict(id="1.19.3-fabric", minecraft="1.19.3", loader="fabric")
        releases = {"1.19.3": {"sha1": "fixture"}}
        old = dict(targets=[excluded, kept], releases=releases,
                   verification={row["id"]: {"build": True} for row in (excluded, kept)})
        new = dict(targets=[kept], releases=releases)
        matrix.preserve_results(old, new)
        self.assertEqual(new["verification"], {"1.19.3-fabric": {"build": True}})
        with self.assertRaisesRegex(ValueError, "1.19.3-fabric"):
            matrix.preserve_results(old, dict(targets=[], releases=releases))

    def test_table_distinguishes_excluded_forge_from_incompatible_fabric_integrations(self):
        data = {"targets": [dict(id=f"{mc}-fabric", minecraft=mc, loader="fabric", profiles={}, loaderVersion="0.20.1")
                            for mc in ("1.20.5", "1.19")],
                "releases": {"1.20.5": {"unavailable": ["forge"]}, "1.19": {"unavailable": []}},
                "sources": {}}
        lines = matrix.render(data, {}).splitlines()
        for target in data["targets"]:
            row = next(line for line in lines if line.startswith(f"| {target['id']} |"))
            self.assertIn("[Incompatible]" if target["minecraft"] == "1.19" else "No profile",
                          row.split("|")[10])
        excluded = next(line for line in lines if line.startswith("SimpleChat excludes Minecraft "))
        self.assertIn("1.20.5", excluded)

    def test_conflicts_are_specific_to_the_tested_loader_and_provider(self):
        def conflict(game, loader, mod="ftbteams"):
            return matrix.known_conflict(dict(minecraft=game, loader=loader), mod)

        self.assertFalse(conflict("1.19.1", "forge"))
        self.assertFalse(conflict("1.19.3", "forge"))
        self.assertFalse(conflict("1.19.3", "fabric"))
        self.assertTrue(conflict("1.19", "quilt", "vanish"))
        self.assertFalse(conflict("1.19", "quilt", "placeholder"))
        self.assertFalse(conflict("1.20.5", "quilt"))
        self.assertFalse(conflict("26.2", "neoforge"))
        self.assertFalse(conflict("26.3", "neoforge"))
        self.assertFalse(conflict("26.4", "neoforge"))

    def test_profiles_require_matching_mappings(self):
        target = dict(minecraft="1.21", loader="fabric", mappings="mojang", artifact="a", loaderVersion="0.20.1")
        profile = {"loader": {"maven": "a"}, "intermediary": {"version": "0.0.0"}}
        with patch.object(matrix, "download", return_value=json.dumps(profile)):
            with self.assertRaises(ValueError):
                matrix.check_profile(target)
            target.update(minecraft="26.1", mappings="unobfuscated")
            matrix.check_profile(target)

    def test_refresh_invalidates_only_changed_targets_and_prevents_removal(self):
        old = self.catalog
        first, second = (r["id"] for r in old["targets"][:2])
        old["verification"] = {id_: {"id": id_, "build": True} for id_ in (first, second)}
        new = copy.deepcopy(old)
        del new["verification"]
        new["targets"][0]["loaderVersion"] = "0.99.0"
        matrix.preserve_results(old, new)
        self.assertEqual(list(new["verification"]), [second])
        new["targets"].pop()
        with self.assertRaises(ValueError):
            matrix.preserve_results(old, new)

    def test_results_distinguish_build_launch_and_functionality(self):
        self.assertEqual(matrix.status({}), "Not verified")
        self.assertEqual(matrix.status({"build": False}), "Blocked")
        self.assertEqual(matrix.status({"build": True}), "Build passed")
        self.assertEqual(matrix.status({"build": True, "startup": True}), "Server startup passed")
        self.assertEqual(matrix.status({"build": True, "startup": False}), "Partially tested")
        with tempfile.TemporaryDirectory() as d:
            key = self.catalog["targets"][0]["id"]
            path = Path(d, key + ".json")
            path.write_text(json.dumps(dict(id=key, build=True, startup=True, functional=True)), encoding="utf-8")
            reports = matrix.read_reports(self.catalog, Path(d))
            self.assertIn("Functional tests passed", matrix.render(self.catalog, reports))
            self.assertIn(f"| Total | {len(self.catalog['targets'])} | 1 | 1 | 1 |", matrix.render(self.catalog, reports))
            for bad in (dict(id=key, build="true"), dict(id=key, build=False, functional=True),
                        dict(id=key, build=True, startup=False, functional=True),
                        dict(id=key, build=True, sha256="incomplete"), dict(id="other", build=True)):
                path.write_text(json.dumps(bad), encoding="utf-8")
                with self.assertRaises(ValueError):
                    matrix.read_reports(self.catalog, Path(d))


class ForgeInstallerTests(unittest.TestCase):
    def test_leading_zero_gradle_directory_still_requires_full_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw = b"9"
            digest = hashlib.sha1(raw).hexdigest()
            self.assertTrue(digest.startswith("0"))
            relative = "org/example/1/example-1.jar"
            artifact = {"sha1": digest, "path": relative}
            profile = {"libraries": [{"name": "org:example:1", "downloads": {"artifact": artifact}}]}
            source = root / "caches/modules-2/files-2.1/org/example/1" / digest.lstrip("0") / "example-1.jar"
            source.parent.mkdir(parents=True)
            source.write_bytes(raw)
            with patch.object(os, "environ", {"GRADLE_USER_HOME": tmp}):
                forge_server.seed_libraries(profile, root)
            self.assertEqual((root / "libraries" / relative).read_bytes(), raw)

    def test_only_seed_verified_gradle_artifacts_at_their_official_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            directory = root / "instance"
            relative = "net/example/loader/1.0/loader-1.0.jar"
            digest = hashlib.sha1(b"valid").hexdigest()
            artifact = {"sha1": digest, "path": relative}
            lib = {"name": "net.example:loader:1.0@jar", "downloads": {"artifact": artifact}}
            profile = {"libraries": [lib]}
            source = root / "caches/modules-2/files-2.1/net.example/loader/1.0" / digest / "loader-1.0.jar"
            dest = directory / "libraries" / relative
            source.parent.mkdir(parents=True)
            with patch.object(os, "environ", {"GRADLE_USER_HOME": tmp}):
                source.write_bytes(b"corrupt")
                forge_server.seed_libraries(profile, directory)
                self.assertFalse(dest.exists())
                source.write_bytes(b"valid")
                artifact["path"] = "../../loader-1.0.jar"
                forge_server.seed_libraries(profile, directory)
                self.assertFalse((root / "loader-1.0.jar").exists())
                artifact["path"] = relative
                forge_server.seed_libraries(profile, directory)
                self.assertEqual(dest.read_bytes(), b"valid")


class VanillaProtocolTests(unittest.TestCase):
    def test_quilt_264_direct_launcher_uses_only_loader_libraries_and_final_server(self):
        row = dict(id="26.4-quilt", loader="quilt", loaderVersion="0.30.2", minecraft="26.4",
                   artifact="org.quiltmc:quilt-loader:0.30.2", mappings="unobfuscated",
                   loaderLibrariesFrom="26.4-pre-1")
        profile = {"inheritsFrom": "26.4-pre-1", "mainClass": "org.quiltmc.loader.impl.launch.knot.KnotServer",
                   "libraries": [{"name": row["artifact"] if name == "org.quiltmc:quilt-loader" else name + ":1"}
                                 for name in sorted(matrix.QUILT_264_SERVER_LIBRARIES)]}
        with tempfile.TemporaryDirectory() as tmp, patch.object(smoke, "WORK", Path(tmp)):
            server = Path(tmp) / "server.jar"
            for game in ("26.4", "26.4-pre-1"):
                with zipfile.ZipFile(server, "w") as jar:
                    jar.writestr("version.json", json.dumps({"id": game, "protocol_version": 778}))
                with (patch.object(matrix, "download", return_value=json.dumps(profile)) as fetched,
                      patch.object(smoke, "minecraft_server", return_value=server) as mojang,
                      patch.object(smoke, "library", return_value="loader.jar")):
                    if game == "26.4":
                        command, protocol = smoke.launcher(row, {})
                        self.assertEqual(protocol, 778)
                        self.assertIn(str(server), command[command.index("-cp") + 1].split(os.pathsep))
                        mojang.assert_called_once_with(row, {})
                    else:
                        with self.assertRaisesRegex(ValueError, "Unexpected Mojang game"):
                            smoke.launcher(row, {})
                    fetched.assert_called_once_with(
                        f"{matrix.META['quilt']}/loader/26.4-pre-1/0.30.2/server/json")
        profile["libraries"].append({"name": "org.quiltmc:hashed:26.4-pre-1"})
        with patch.object(matrix, "download", return_value=json.dumps(profile)):
            with self.assertRaisesRegex(ValueError, "Unexpected direct Quilt launcher libraries"):
                matrix.check_profile(row)

    def test_only_quilt_with_bundled_log4j_keeps_server_off_application_classpath(self):
        profile = {"inheritsFrom": "test", "libraries": [{"name": "loader"}], "mainClass": "Main"}
        with tempfile.TemporaryDirectory() as tmp:
            server = Path(tmp) / "test server.jar"
            for loader, bundled in (("quilt", True), ("quilt", False), ("fabric", True)):
                with zipfile.ZipFile(server, "w") as jar:
                    jar.writestr("version.json", '{"protocol_version":754}')
                    if bundled:
                        jar.writestr("org/apache/logging/log4j/Logger.class", b"")
                row = dict(id="test", loader=loader, loaderVersion="1", minecraft="test", artifact="loader")
                with (self.subTest(loader=loader, bundled=bundled),
                      patch.object(smoke, "WORK", Path(tmp)),
                      patch.object(matrix, "download", return_value=json.dumps(profile)),
                      patch.object(smoke, "minecraft_server", return_value=server),
                      patch.object(smoke, "library", return_value="loader.jar")):
                    command, _ = smoke.launcher(row, {})
                    paths = command[command.index("-cp") + 1].split(os.pathsep)
                    separate = loader == "quilt" and bundled
                    self.assertEqual(f"-Dloader.gameJarPath.server={server}" in command, separate)
                    self.assertEqual(str(server) in paths, not separate)

    def test_json_components_are_combined_in_display_order(self):
        self.assertEqual(smoke.plain_text(["a", {"text": "б", "extra": [{"text": "🙂"}]}]), "aб🙂")

    def test_network_nbt_preserves_unicode_and_leaves_overlay_flag(self):
        # Unnamed compound with a styled sibling. Java writes the emoji as two UTF-16 surrogates.
        data = io.BytesIO(b"\x0a\x08\x00\x04text\x00\x01a"
                          b"\x09\x00\x05extra\x0a\x00\x00\x00\x02"
                          b"\x08\x00\x00\x00\x02\xd0\xb1\x00"
                          b"\x01\x00\x04bold\x01\x08\x00\x04text\x00\x06\xed\xa0\xbd\xed\xb9\x82"
                          b"\x00\x00\x01")
        self.assertEqual(smoke.plain_text(smoke.read_nbt(data)), "aб🙂")
        self.assertEqual(data.read(), b"\x01")

    def test_varints_and_utf8_lengths(self):
        for n in (0, 1, 127, 128, 763, 1048576):
            self.assertEqual(smoke.read_varint(io.BytesIO(smoke.varint(n))), n)
        text = 'Привет $1 \\ "hello" 🙂' * 8
        self.assertEqual(smoke.read_string(io.BytesIO(smoke.string(text))), text)

    def test_corrupt_download_is_rejected(self):
        with self.assertRaises(ValueError):
            smoke.verify(b"jar", "0" * 40, "test")


if __name__ == "__main__":
    unittest.main()
