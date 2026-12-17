"""No network, publication or live credentials in these regression checks."""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import ci
import maintenance
import release
import upstream


class Sandbox(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        cwd = Path.cwd()
        self.addCleanup(os.chdir, cwd)
        os.chdir(tmp.name)
        output = contextlib.redirect_stdout(io.StringIO())
        output.__enter__()
        self.addCleanup(output.__exit__, None, None, None)
        # Restoring the real Windows environment via patch.dict would drop Git's empty config values.
        env = patch.object(os, "environ", {**os.environ, "MINECRAFT_EULA": "", "PUB_CURSEFORGE_PROJECT_ID": ""})
        env.start()
        self.addCleanup(env.stop)
        Path("gradle.properties").write_text("mod_version=2.0.0\n")
        release.MATRIX.parent.mkdir(parents=True)
        release.REPORTS.mkdir(parents=True)
        release.DIST.mkdir()
        self.target = "1.20.1-fabric"
        self.matrix = {"targets": [{"id": self.target, "minecraft": "1.20.1", "loader": "fabric", "java": 17,
                                    "loaderVersion": "0.19.0", "mappings": "mojang", "profiles": {}}],
                       "releases": {"1.20.1": {"sha1": "0123"}}, "integrationFiles": {}}
        release.MATRIX.write_text(json.dumps(self.matrix))
        self.path = release.jar_for(self.target, release.version())
        self.artifact = runpy.run_path(str(cwd / "build-logic/artifact.py"))
        self.report = release.REPORTS / (self.target + ".json")
        self.data = self.fixture(self.matrix["targets"][0])

    def fixture(self, row, **checks):
        """A tiny ZIP with descriptors and class headers for the real offline JAR verifier."""
        path = release.jar_for(row["id"], release.version())
        with zipfile.ZipFile(path, "w") as jar:
            descriptors = self.artifact["descriptors"](row)
            for name, payload in descriptors.items():
                jar.writestr(name, payload)
            jar.writestr("simplechat.json", (self.artifact["RESOURCES"] / "simplechat.json").read_bytes())
            for name in ["LICENSE", "LICENSE-stonecutter-template", "assets/simplechat/icon.png"]:
                jar.writestr(name, "fixture")
            mixins = json.loads(descriptors[self.artifact["MIXINS"]])["mixins"]
            root = self.artifact["ROOT"].replace(".", "/")
            for name in ["SimpleChat", "platform/Entrypoint", "api/event/PlayerChatCallback", "api/Placeholders",
                         "chat/ChatRouter", "formatting/ChatFormatter", "config/ConfigStore",
                         *("mixin/" + mixin for mixin in mixins)]:
                jar.writestr(f"{root}/{name}.class", b"\xca\xfe\xba\xbe\x00\x00\x00\x3dnet/minecraft/class_1")
            if "integrations" in row:
                header = b"\xca\xfe\xba\xbe\x00\x00\x00\x3d"
                refs = []
                for key, adapter in self.artifact["ADAPTERS"].items():
                    if row["integrations"].get(key):
                        refs.append(adapter.encode())
                        jar.writestr(f"{root}/integration/{adapter}.class", header)
                jar.writestr(f"{root}/integration/Integrations.class", header + b" ".join(refs))
                jar.writestr(f"{root}/integration/IntegrationSupport.class", header)
        data = {"id": row["id"], "build": True, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), **checks}
        (release.REPORTS / (row["id"] + ".json")).write_text(json.dumps(data))
        return data

    def prepare(self):
        with patch.object(release, "changelog", return_value="notes"):
            return release.prepare([self.target], "v2.0.0")

    def test_missing_integration_must_be_absent_from_jar(self):
        row = dict(self.matrix["targets"][0], integrations={"luckperms": "5.4.88", "ftbteams": None})
        self.fixture(row)
        self.artifact["verify"](row, self.path)
        with zipfile.ZipFile(self.path, "a") as jar:
            self.assertEqual(json.loads(jar.read("simplechat.integrations.json")), {"luckperms": "5.4.88"})
            package = self.artifact["ROOT"].replace(".", "/")
            jar.writestr(f"{package}/integration/FTBTeamsIntegration.class", b"unexpected")
        with self.assertRaisesRegex(ValueError, "Incorrect optional adapter"):
            self.artifact["verify"](row, self.path)

    def test_release_with_server_checks_needs_matching_optional_evidence(self):
        import integration_catalog
        row = self.matrix["targets"][0]
        row["integrations"] = {}
        file = dict(id="luckperms", version="5.4.88", channel="release", sha1="a" * 40,
                    url="https://cdn.modrinth.com/data/test.jar", filename="test.jar", dependencies=[])
        integration_catalog.apply(self.matrix, {"luckperms": {self.target: [file]}, "ftbteams": {}})
        release.MATRIX.write_text(json.dumps(self.matrix))
        report = self.fixture(row, startup=True, functional=True)
        with patch.dict(os.environ, {"MINECRAFT_EULA": "", "GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "push",
                                     "GITHUB_REF": "refs/tags/v2.0.0", "PUB_MODS_ENABLE": "true"}), \
                patch.object(subprocess, "run") as gh, patch.object(release, "upload") as upload:
            with self.assertRaisesRegex(ValueError, "missing successful luckperms"):
                release.publish(self.prepare())
            gh.assert_not_called()
            upload.assert_not_called()
        folder = release.REPORTS.parent / "integrations"
        folder.mkdir()
        path = folder / (integration_catalog.report_name(row, file) + ".json")
        evidence = integration_catalog.identity(row, file, report["sha256"])
        evidence.update(startup=True, commands=True, shutdown=True, functional=False)
        path.write_text(json.dumps(evidence))
        with self.assertRaisesRegex(ValueError, "failed optional integration"):
            self.prepare()
        with patch.dict(os.environ, {"MINECRAFT_EULA": "true", "INTEGRATION_VERSIONS": "bounds"}):
            path.write_text(json.dumps(dict(evidence, sha256="b" * 64)))
            with self.assertRaisesRegex(ValueError, "missing successful luckperms"):
                self.prepare()
            path.write_text(json.dumps(dict(evidence, functional=True)))
            self.assertTrue(self.prepare()["files"][0]["checks"]["integrations"]["luckperms"]["5.4.88"])

    def test_release_requires_interior_versions_when_login_or_bootstrap_is_patched(self):
        with patch.dict(os.environ, {"INTEGRATION_VERSIONS": "bounds"}):
            for loader in release.LOADERS:
                self.assertEqual(release.integration_mode(dict(loader=loader, minecraft="1.19")),
                                 "all" if loader == "forge" else "bounds")
                self.assertEqual(release.integration_mode(dict(loader=loader, minecraft="1.21.5")), "all")
                self.assertEqual(release.integration_mode(dict(loader=loader, minecraft="1.21.6")), "bounds")
                self.assertEqual(release.integration_mode(dict(loader=loader, minecraft="1.21.1")),
                                 "all" if loader in ("forge", "neoforge") else "bounds")
                self.assertEqual(release.integration_mode(dict(loader=loader, minecraft="1.19.2")),
                                 "all" if loader in ("fabric", "quilt") else "bounds")
                for mc in ("1.20.5", "1.20.6", "1.21.10", "26.1", "26.1.1", "26.1.2"):
                    self.assertEqual(release.integration_mode(dict(loader=loader, minecraft=mc)),
                                     "all" if loader == "neoforge" else "bounds")

    def test_forge_config_shutdown_only_on_affected_dedicated_server(self):
        specific = {"51.0.33": "ForgeWatcherShutdownMixin", "59.0.5": "ForgeConfigShutdownMixin"}
        for loader, mc, version in (("forge", "1.21", "51.0.33"), ("forge", "1.21", "51.0.34"),
                                    ("forge", "1.21.9", "59.0.5"), ("forge", "1.21.9", "59.0.6"),
                                    ("forge", "1.21.10", "60.0.0"), ("neoforge", "1.21.9", "21.9.1")):
            row = dict(loader=loader, minecraft=mc, loaderVersion=version, java=21)
            config = json.loads(self.artifact["descriptors"](row)["simplechat.mixins.json"])
            self.assertFalse(set(specific.values()).intersection(config["mixins"]))
            self.assertEqual(config.get("server", []), [specific[version]] if version in specific else [])

    def test_optional_mixins_follow_the_target_and_disappear_without_luckperms(self):
        def hooks(mc, loader, enabled=True):
            row = dict(loader=loader, minecraft=mc, loaderVersion="51.0.0", java=21,
                       integrations={"luckperms": "5.4.57" if enabled else None})
            config = json.loads(self.artifact["descriptors"](row)["simplechat.mixins.json"])
            return set(config["mixins"]) - {"CommandsMixin", "PlayerListMixin"}

        for loader in release.LOADERS:
            for mc in ("1.19", "1.19.1", "1.19.3", "1.20.5", "1.20.6", "1.21", "1.21.5"):
                self.assertFalse(hooks(mc, loader, False))
            for mc in ("1.20.5", "1.20.6"):
                self.assertEqual(hooks(mc, loader), {"NeoResourceLocationMixin"} if loader == "neoforge" else set())
            self.assertIn("EarlyConfigMixin", hooks("1.21.5", loader))
            self.assertFalse(hooks("1.21.6", loader))
        self.assertEqual(hooks("1.19.3", "fabric"), {"OfflineProfileMixin"})
        self.assertEqual(hooks("1.19", "forge"), {"ForgePlayerEventMixin"})
        self.assertFalse(hooks("1.19.1", "forge"))
        self.assertFalse(hooks("1.19.3", "forge"))
        self.assertFalse(hooks("1.19.4", "quilt"))
        self.assertEqual(hooks("1.21.1", "forge"), {"ForgeLuckPermsMixin"})
        self.assertIn("NeoLuckPermsTaskMixin", hooks("1.21.2", "neoforge"))
        self.assertFalse(hooks("1.21.4", "neoforge"))
        for mc in ("1.21.9", "1.21.10", "1.21.11", "26.1", "26.1.1", "26.1.2"):
            self.assertEqual(hooks(mc, "neoforge"), {"NeoLuckPermsLoginMixin"})
            self.assertFalse(hooks(mc, "neoforge", False))
            self.assertFalse(hooks(mc, "forge"))
        self.assertFalse(hooks("26.2", "neoforge"))

    def test_ftb_1202_mixins_follow_the_optional_profile(self):
        hooks = {"Ftb1202AdvancementsMixin", "Ftb1202TeamNbtMixin", "Ftb1202PlayerNbtMixin"}
        plugin = "me.vetustus.server.simplechat.compat.Ftb1202Plugin"
        for loader in release.LOADERS:
            for mc in ("1.20.1", "1.20.2", "1.20.3"):
                for version in (None, "2001.3.2"):
                    with self.subTest(loader=loader, minecraft=mc, ftbteams=version):
                        row = dict(loader=loader, minecraft=mc, loaderVersion="1.0.0", java=17,
                                   integrations={"ftbteams": version})
                        config = json.loads(self.artifact["descriptors"](row)["simplechat.mixins.json"])
                        expected = mc == "1.20.2" and loader in ("fabric", "quilt") and version is not None
                        self.assertEqual(hooks.intersection(config["mixins"]), hooks if expected else set())
                        self.assertEqual(config.get("plugin") == plugin, expected)

    def test_ftb_mixins_follow_the_optional_dedicated_server_profile(self):
        hooks_by_game = {
            "1.20.5": {"Ftb1205PacketMixin", "Ftb1205TeamMessageMixin"},
            "1.21.2": {"Ftb1212IconsMixin", "Ftb1212ArgumentsMixin", "Ftb1212CommandWireMixin",
                       "Ftb1212CommandSourceMixin", "Ftb1212CloneMixin", "Ftb1212PermissionsMixin"},
            "26.3": {"Ftb263ArgumentsMixin", "Ftb263CommandWireMixin", "Ftb263LibraryItemsMixin",
                     "Ftb263AdvancementsMixin"},
        }
        neo_hooks = {"Ftb263NeoArgumentsMixin", "Ftb263NeoPayloadMixin", "Ftb263NeoPacketMixin"}
        shared_264 = {
            "Ftb263LibraryItemsMixin", "Ftb263AdvancementsMixin",
            "Ftb264AbiMixin", "Ftb264ArgumentsMixin", "Ftb264CommandWireMixin", "Ftb264DispatcherAccessor",
            "Ftb264ParseContextMixin", "Ftb264ParseSourceMixin", "Ftb264PermissionsMixin",
            "Ftb264ScoreboardColorMixin", "Ftb264SuggestionSourceMixin", "Ftb264TeamCommandMixin",
            "Ftb264TeamSuggestionMixin",
        }
        hooks_264 = {
            "fabric": shared_264 | {"Ftb264FabricEntrypointMixin", "Ftb264FabricParseContextMixin"},
            "neoforge": shared_264 | {"Ftb264NeoEntrypointMixin", "Ftb264NeoMiscMixin",
                                      "Ftb263NeoPayloadMixin", "Ftb263NeoPacketMixin"},
        }
        hooks = set().union(*hooks_by_game.values(), neo_hooks, *hooks_264.values())
        for loader in release.LOADERS:
            for mc in ("1.20.4", "1.20.5", "1.20.6", "1.21.1", "1.21.2", "1.21.3", "26.2", "26.3", "26.4"):
                for version in (None, "2004.1.2"):
                    with self.subTest(loader=loader, minecraft=mc, ftbteams=version):
                        row = dict(loader=loader, minecraft=mc, loaderVersion="1.0.0", java=21,
                                   integrations={"ftbteams": version})
                        config = json.loads(self.artifact["descriptors"](row)["simplechat.mixins.json"])
                        expected = hooks_by_game.get(mc, set()) if loader in ("fabric", "quilt") and version else set()
                        if loader == "neoforge" and mc == "26.3" and version:
                            expected = (hooks_by_game[mc] - {"Ftb263ArgumentsMixin"}) | neo_hooks
                        if mc == "26.4" and version:
                            expected = hooks_264.get(loader, set())
                        self.assertEqual(hooks.intersection(config.get("server", [])), expected)
                        self.assertFalse(hooks.intersection(config["mixins"]))
                        plugin = f"me.vetustus.server.simplechat.compat.Ftb{mc.replace('.', '')}Plugin"
                        self.assertEqual(config.get("plugin") == plugin, bool(expected))

    def test_extra_loader_and_foreign_classes_are_rejected_even_with_a_new_digest(self):
        row = self.matrix["targets"][0]
        for name in ("quilt.mod.json", "external/OtherMod.class"):
            self.fixture(row)
            with zipfile.ZipFile(self.path, "a") as jar:
                jar.writestr(name, b"unexpected")
            self.report.write_text(json.dumps({**self.data, "sha256": hashlib.sha256(self.path.read_bytes()).hexdigest()}))
            with self.assertRaisesRegex(ValueError, "Unexpected"):
                release.validate(row, "2.0.0")

    def test_neoforge_264_network_filter_fix_is_only_in_the_affected_builds(self):
        affected = ("26.4.0.33-beta", "26.4.0.34-beta")
        for version in (*affected, "26.4.0.32-beta", "26.4.0.35-beta"):
            row = dict(loader="neoforge", minecraft="26.4", loaderVersion=version, java=25,
                       integrations={"ftbteams": "26.1.2.5"})
            config = json.loads(self.artifact["descriptors"](row)["simplechat.mixins.json"])
            self.assertEqual("Neo264NetworkFiltersMixin" in config["server"], version in affected)

    def test_forge_50_targets_java_21_with_upstream_mixin_085(self):
        row = dict(loader="forge", minecraft="1.20.6", loaderVersion="50.2.15", java=21)
        files = self.artifact["descriptors"](row)
        self.assertEqual(json.loads(files["simplechat.mixins.json"])["compatibilityLevel"], "JAVA_17")
        self.assertIn('versionRange="[1.20.6]"', files["META-INF/mods.toml"])

    def test_dry_run_is_offline_and_has_full_payloads(self):
        with patch("urllib.request.urlopen") as net, patch.object(subprocess, "run") as gh:
            plan = self.prepare()
            self.assertNotIn("curseforge", plan["files"][0]["uploads"])
            with patch.dict(os.environ, {"PUB_CURSEFORGE_PROJECT_ID": "1234"}):
                plan = self.prepare()
            payload = plan["files"][0]["uploads"]
            self.assertEqual(payload["modrinth"]["project_id"], "O2DN3m2D")
            self.assertEqual(payload["modrinth"]["version_number"], "2.0.0")
            self.assertEqual(payload["curseforge"]["gameVersionNames"][:2], ["1.20.1", "Fabric"])
            self.assertTrue((release.OUTPUT / "SHA256SUMS").read_text().startswith(self.data["sha256"]))
            net.assert_not_called()
            gh.assert_not_called()

    def test_scoped_tag_uses_same_targets_for_ci_and_publication(self):
        fabric = self.matrix["targets"][0]
        quilt = dict(fabric, id="1.20.1-quilt", loader="quilt")
        other = dict(fabric, id="1.21.6-fabric", minecraft="1.21.6")
        unrelated = dict(fabric, id="1.20.10-fabric", minecraft="1.20.10")
        selected = [fabric, quilt, other]
        self.matrix["targets"] = selected + [unrelated]
        release.MATRIX.write_text(json.dumps(self.matrix))
        notes = Path("docs/releases")
        notes.mkdir(parents=True)
        (notes / "2.0.0.json").write_text('{"minecraft": ["1.20.1", "1.21.6"]}')
        (notes / "2.0.0.md").write_text("Fix chat in these versions.")
        for row in selected:
            self.fixture(row, startup=True, functional=True)
        (release.DIST / release.jar_for(unrelated["id"], "2.0.0").name).touch()
        tag = "v2.0.0"
        script = Path(ci.__file__).resolve()
        output = subprocess.check_output([sys.executable, str(script), "plan", "--release-tag", tag])
        planned = [key for batch in json.loads(output)["include"] for key in batch["targets"].split()]
        self.assertEqual(planned, [row["id"] for row in selected])
        env = {"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "push", "GITHUB_REF": f"refs/tags/{tag}",
               "GH_TOKEN": "test", "PUB_MODS_ENABLE": "true", "PUB_MODRINTH_TOKEN": "test",
               "PUB_CURSEFORGE_PROJECT_ID": "1234"}
        with patch.dict(os.environ, env), patch.object(subprocess, "run") as gh, \
                patch.object(release, "upload", return_value="mock") as upload:
            plan = release.prepare(tag=tag)
            self.assertEqual(plan["minecraft"], ["1.20.1", "1.21.6"])
            self.assertEqual([item["id"] for item in plan["files"]], planned)
            self.assertEqual(plan["curseforgeProject"], "")
            self.assertEqual((release.OUTPUT / "SHA256SUMS").read_text().count("\n"), 3)
            with self.assertRaisesRegex(ValueError, "exactly the game's targets"):
                release.publish(dict(plan, files=plan["files"][:-1]))
            gh.assert_not_called()
            upload.assert_not_called()
            release.publish(plan)
            self.assertEqual([call.args[3]["game_versions"] for call in upload.call_args_list],
                             [["1.20.1"], ["1.20.1"], ["1.21.6"]])
            self.assertEqual([call.args[3]["loaders"] for call in upload.call_args_list],
                             [["fabric"], ["quilt"], ["fabric"]])
            for call in upload.call_args_list:
                self.assertIn("**Minecraft:** 1.20.1, 1.21.6", call.args[3]["changelog"])
                self.assertIn("Fix chat in these versions.", call.args[3]["changelog"])
            self.assertEqual(gh.call_args_list[0].args[0][-3:], [item["path"] for item in plan["files"]])
            self.assertIn("--latest=false", gh.call_args_list[-1].args[0])

    def test_scoped_release_config_is_per_mod_version_and_rejects_unknown_game(self):
        notes = Path("docs/releases")
        notes.mkdir(parents=True)
        (notes / "2.0.0.json").write_text('{"minecraft": ["1.20.1", "1.99"]}')
        self.assertEqual(release.tag_scope("v2.0.1", "2.0.1"), ())
        self.assertEqual(release.tag_scope("v2.0.0+mc1.20.1", "2.0.0"), ("1.20.1",))
        with self.assertRaisesRegex(ValueError, "1.99"):
            release.prepare(tag="v2.0.0")
        with self.assertRaisesRegex(ValueError, "does not match"):
            release.prepare(tag="v2.0.0+mc1.20.1", minecraft="1.21.6")
        with self.assertRaisesRegex(ValueError, "distinct"):
            release.prepare(minecraft="1.20.1,1.20.1")

    def test_modrinth_optional_dependencies_choose_latest_verified_stable(self):
        catalog = release.integration_catalog
        row = self.matrix["targets"][0]
        row["integrations"] = {}
        profiles = [
            dict(id="luckperms", version=version, channel=channel, sha1=digit * 40,
                 url=f"https://cdn.modrinth.com/data/Vebnzrzj/versions/{version}/LuckPerms.jar",
                 filename="LuckPerms.jar", client="vanilla", dependencies=[])
            for digit, version, channel in [
                ("a", "5.4.88", "release"),
                ("b", "5.4.99", "release"),
                ("c", "5.4.100", "release"),
                ("d", "5.4.101", "release"),
                ("e", "5.4.102", "beta"),
            ]
        ]
        catalog.apply(self.matrix, {"luckperms": {self.target: profiles}, "ftbteams": {}})
        release.MATRIX.write_text(json.dumps(self.matrix))
        report = self.fixture(row, startup=True, functional=True)
        listed = {
            f["sha1"]: dict(project="Vebnzrzj", version=f["version"], game_versions=["1.20.1"],
                            loaders=["quilt" if f["version"] == "5.4.101" else "fabric"])
            for f in profiles
        }
        release.MODRINTH_DEPENDENCIES.write_text(json.dumps(listed))
        folder = release.REPORTS.parent / "integrations"
        folder.mkdir()
        for profile in profiles:
            digest = "f" * 64 if profile["version"] == "5.4.100" else report["sha256"]
            evidence = dict(catalog.identity(row, profile, digest), startup=True, commands=True,
                            shutdown=True, functional=True)
            (folder / (catalog.report_name(row, profile) + ".json")).write_text(json.dumps(evidence))
        fabric = release.prepare([self.target], "v2.0.0")["files"][0]["uploads"]["modrinth"]
        self.assertEqual(fabric["dependencies"], [
            {"project_id": "Vebnzrzj", "version_id": "5.4.99", "dependency_type": "optional"}])
        self.assertEqual(row["integrations"]["luckperms"], "5.4.88")
        self.assertEqual(fabric["name"], "2.0.0 for Minecraft 1.20.1 (Fabric)")
        self.assertEqual(fabric["changelog"].count("/docs/INTEGRATIONS.md"), 1)
        self.assertIn("modrinth.com/project/Vebnzrzj/version/5.4.99", fabric["changelog"])
        release.preview_copy("v2.0.0")
        preview = release.COPY_PREVIEW / "modrinth" / f"{self.target}.md"
        self.assertIn("modrinth.com/project/Vebnzrzj/version/5.4.99", preview.read_text(encoding="utf-8"))
        self.path.unlink()
        release.preview_copy("v2.0.0")
        self.assertIn("(minimum supported)", preview.read_text(encoding="utf-8"))
        self.assertNotIn("modrinth.com/project/Vebnzrzj/version/5.4.99", preview.read_text(encoding="utf-8"))
        backport = dict(profiles[0], channel="backport")
        with patch.object(release.integration_catalog, "profiles",
                          side_effect=lambda data, target, mod: [backport] if mod == "vanish" else []):
            notes, dependencies = release.optional_integrations(self.matrix, listed, row)
        self.assertEqual(dependencies, [])
        self.assertNotIn(backport["url"], notes[0])
        self.assertIn("backport", notes[0])

    def test_draft_copy_can_be_previewed_but_blocks_publication(self):
        notes = Path("docs/releases")
        notes.mkdir(parents=True)
        (notes / "2.0.0.md").write_text(release.DRAFT_COPY + "\n\nOwner review\n\n" + release.GITHUB_ONLY
                                        + "\n\nInstall instructions")
        plan = release.prepare(tag="v2.0.0")
        preview = release.OUTPUT / "modrinth" / f"{self.target}.md"
        self.assertTrue(plan["copyDraft"])
        self.assertIn("Owner review", preview.read_text(encoding="utf-8"))
        self.assertNotIn(release.DRAFT_COPY, preview.read_text(encoding="utf-8"))
        self.assertNotIn("Install instructions", preview.read_text(encoding="utf-8"))
        github_notes = (release.OUTPUT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("Install instructions", github_notes)
        self.assertIn("/releases/download/v2.0.0/", github_notes)
        env = {"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "push", "GITHUB_REF": "refs/tags/v2.0.0",
               "PUB_MODS_ENABLE": "true"}
        with patch.dict(os.environ, env), patch.object(subprocess, "run") as gh, patch.object(release, "upload") as upload:
            with self.assertRaisesRegex(ValueError, "owner approval"):
                release.publish(plan)
            gh.assert_not_called()
            upload.assert_not_called()

    def test_rejects_foreign_version_missing_target_and_unverified_jar(self):
        with self.assertRaisesRegex(ValueError, "Expected tag"):
            release.prepare(tag="v1.9.3")
        with patch.object(release, "changelog", return_value="notes"), self.assertRaisesRegex(ValueError, "Unknown"):
            release.prepare(["1.77-fabric"])
        self.path.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            self.prepare()
        self.matrix["targets"].append({**self.matrix["targets"][0], "loader": "quilt", "id": "1.20.1-quilt"})
        release.MATRIX.write_text(json.dumps(self.matrix))
        with self.assertRaisesRegex(ValueError, "1/2 targets: 1.20.1-quilt"):
            release.prepare()
        (release.DIST / "dev.jar").touch()
        with self.assertRaisesRegex(ValueError, "Unexpected JAR"):
            release.prepare()

    def test_production_requires_chat_on_every_target_not_just_server_startup(self):
        self.fixture(self.matrix["targets"][0], startup=True)
        with patch.dict(os.environ, {"MINECRAFT_EULA": "true"}), self.assertRaisesRegex(ValueError, "chat result"):
            self.prepare()
        plan = {"files": [{"id": "1.20.1-fabric", "checks": {"startup": True, "functional": True}},
                          {"id": "1.16.5-forge", "checks": {"startup": True}}]}
        self.assertEqual(release.missing_chat_checks(plan), ["1.16.5-forge"])

    def test_server_failure_and_requested_but_missing_evidence_block_publish(self):
        with patch.dict(os.environ, {"MINECRAFT_EULA": "true"}), self.assertRaisesRegex(ValueError, "missing requested"):
            self.prepare()
        for field in ("build", "startup", "functional"):
            with self.subTest(field=field):
                self.report.write_text(json.dumps({**self.data, field: False}))
                with self.assertRaises(ValueError):
                    self.prepare()

    def test_all_loaders_run_smoke_and_require_its_report_only_after_opt_in(self):
        for loader, limit in {"fabric": 480, "quilt": 480, "forge": 1800, "neoforge": 1800}.items():
            key = "1.20.1-" + loader
            row = {**self.matrix["targets"][0], "loader": loader, "id": key}
            release.MATRIX.write_text(json.dumps({"targets": [row]}))
            self.fixture(row)
            with self.subTest(loader=loader), patch.object(ci, "tail_run") as run:
                with patch.object(release, "validate"):
                    ci.build([key])
                    self.assertEqual(run.call_count, 1)
                    run.reset_mock()
                    with patch.dict(os.environ, {"MINECRAFT_EULA": "true"}):
                        ci.build([key])
                    self.assertEqual(run.call_count, 2)
                    self.assertEqual(run.call_args.args[:2], ([sys.executable, "scripts/smoke.py", key], limit))
                with patch.dict(os.environ, {"MINECRAFT_EULA": "true"}), self.assertRaisesRegex(ValueError, "missing requested"):
                    release.validate(row, release.version())

    def test_publication_requires_opt_in_and_a_matching_tag_push(self):
        plan = self.prepare()
        with patch.dict(os.environ, {"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "workflow_dispatch",
                                     "GITHUB_REF": "refs/tags/v2.0.0", "PUB_MODS_ENABLE": "true"}):
            with self.assertRaisesRegex(ValueError, "tag push"):
                release.publish(plan)

    def test_missing_server_results_block_uploads_and_curseforge_is_optional(self):
        fabric = self.matrix["targets"][0]
        quilt = {**fabric, "id": "1.20.1-quilt", "loader": "quilt", "loaderVersion": "0.29.1"}
        self.matrix["targets"].append(quilt)
        release.MATRIX.write_text(json.dumps(self.matrix))
        self.fixture(quilt, startup=True, functional=True)
        env = {"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "push", "GITHUB_REF": "refs/tags/v2.0.0",
               "GH_TOKEN": "test", "PUB_MODS_ENABLE": "true", "PUB_MODRINTH_TOKEN": "test"}
        with patch.dict(os.environ, env), patch.object(release, "changelog", return_value="notes"), \
                patch.object(subprocess, "run") as gh, patch.object(release, "upload", return_value="mock") as upload:
            with self.assertRaisesRegex(ValueError, "1.20.1-fabric"):
                release.publish(release.prepare())
            gh.assert_not_called()
            upload.assert_not_called()
            self.fixture(fabric, startup=True, functional=True)
            release.publish(release.prepare())
            self.assertEqual(upload.call_count, 2)
            self.assertTrue(all(call.args[0].startswith("https://api.modrinth.com/") for call in upload.call_args_list))
            self.assertEqual(gh.call_args_list[0].args[0][:3], ["gh", "release", "create"])
            self.assertEqual(gh.call_args_list[-1].args[0][-1], "--draft=false")

    def test_rejects_other_loader_metadata_even_when_digest_matches(self):
        row = self.matrix["targets"][0]
        self.fixture({**row, "loaderVersion": "99.0.0"})
        with self.assertRaisesRegex(ValueError, "Metadata mismatch"):
            self.prepare()

    def test_tool_failure_before_gradle_summary_keeps_original_cause(self):
        script = ("print('java.lang.IllegalStateException: Unsupported MCP');"
                  "print('* What went wrong:'); print('process failed'); raise SystemExit(1)")
        with self.assertRaisesRegex(RuntimeError, "Unsupported MCP") as error:
            ci.tail_run([sys.executable, "-c", script], 10, io.StringIO())
        self.assertIn("process failed", str(error.exception))

    def test_gradle_failure_reports_nested_test_exception(self):
        script = ("print('* What went wrong:'); print('Test engine discovery failed'); print('* Try:');"
                  "print('Caused by: org.junit.platform.commons.JUnitException: test selector');"
                  "print('Caused by: java.lang.SecurityException: SHA-256 digest error'); raise SystemExit(1)")
        with self.assertRaisesRegex(RuntimeError, "SHA-256 digest error") as error:
            ci.tail_run([sys.executable, "-c", script], 10, io.StringIO())
        self.assertIn("Test engine discovery failed", str(error.exception))

    def test_gradle_rate_limit_is_retained_and_retried_on_another_endpoint(self):
        script = ("print('* What went wrong:'); print('Could not resolve compileClasspath');"
                  "print('Received status code 429 from server: Too Many Requests');"
                  "raise SystemExit(1)")
        with self.assertRaisesRegex(ci.RepositoryFailure, "429"):
            ci.tail_run([sys.executable, "-c", script], 10, io.StringIO())

        args = ["gradlew", "buildAndCollect", "-Ptarget=1.20.1-fabric"]
        log = io.StringIO()
        failure = ci.RepositoryFailure("HTTP 429")
        with patch.dict(os.environ, {"GITHUB_ACTIONS": "true", "SIMPLECHAT_MAVEN_MIRROR": "google"}):
            with patch.object(ci, "tail_run", side_effect=[failure, None]) as run, patch.object(ci.time, "sleep"):
                ci.build_gradle(args, 10, log, offline=False)
            self.assertEqual(run.call_count, 2)
            retry = run.call_args
            self.assertEqual(retry.args[0], args)
            self.assertEqual(retry.kwargs["env"]["SIMPLECHAT_MAVEN_MIRROR"], "central")
            plugin_error = ci.RepositoryFailure("Could not resolve plugin artifact")
            with patch.object(ci, "tail_run", side_effect=[plugin_error, None]) as run, patch.object(ci.time, "sleep"):
                ci.build_gradle(args, 10, log, offline=False)
            self.assertEqual(run.call_args.args[0], args + ["--refresh-dependencies"])
            for offline, error in ((True, failure), (False, RuntimeError("test failed"))):
                with patch.object(ci, "tail_run", side_effect=error) as run, self.assertRaises(RuntimeError):
                    ci.build_gradle(args, 10, log, offline=offline)
                self.assertEqual(run.call_count, 1)

    def test_early_gradle_failure_overrides_stale_success(self):
        self.report.write_text(json.dumps({**self.data, "startup": True, "functional": True}))
        with patch.object(ci, "tail_run", side_effect=subprocess.TimeoutExpired("gradlew", 8)):
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit):
                ci.build([self.target], timeout=8, offline=True, project_cache_dir=".gradle/child")
        report = json.loads(self.report.read_bytes())
        self.assertIs(report["build"], False)
        self.assertNotIn("startup", report)
        self.assertIn("timed out", report["reason"])

    def test_detects_changed_mojang_metadata_and_rejects_removed_targets(self):
        other = json.loads(json.dumps(self.matrix))
        other["verification"] = {"some_previous_test": True}
        self.assertFalse(ci.changed(self.matrix, other))
        other["releases"]["1.20.1"]["sha1"] = "new"
        self.assertIn(self.target, ci.changed(self.matrix, other))
        other["targets"].append({"id": "1.20.1-quilt", "minecraft": "1.20.1", "loader": "quilt"})
        with self.assertRaisesRegex(ValueError, "removed targets"):
            ci.changed(other, self.matrix)

    def test_existing_issue_is_updated(self):
        maintenance.OUT.mkdir(parents=True)
        title = "[SimpleChat/tools] Test"
        calls = [json.dumps([{"title": title, "number": 11}]), ""]
        with patch.dict(os.environ, {"GITHUB_SERVER_URL": "https://github.com",
                                     "GITHUB_REPOSITORY": "owner/project", "GITHUB_RUN_ID": "42"}):
            with patch.object(maintenance, "gh", side_effect=calls) as gh:
                maintenance.issue("tools", "Test", "report")
        self.assertEqual(gh.call_args.args[:3], ("issue", "edit", "11"))

    def test_proposal_requires_a_report_even_if_workflow_says_success(self):
        maintenance.OUT.mkdir(parents=True)
        (maintenance.OUT / "targets.json").write_text(json.dumps({self.target: self.matrix["targets"][0]}))
        (maintenance.OUT / "changes.md").write_text("test")
        env = {"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/heads/v2", "BASE_BRANCH": "v2",
               "DISCOVER_RESULT": "success", "BUILD_RESULT": "success"}
        with patch.dict(os.environ, env), patch.object(maintenance, "issue") as issue, \
                patch.object(maintenance, "push_candidate") as push:
            maintenance.propose()
            issue.assert_called_once()
            push.assert_not_called()
            destination = Path("build/checked") / self.report
            destination.parent.mkdir(parents=True)
            destination.write_bytes(self.report.read_bytes())
            maintenance.propose()
            push.assert_called_once()

    def test_manual_changes_on_bot_branch_are_not_overwritten(self):
        env = {"GITHUB_SHA": "commit"}
        with patch.dict(os.environ, env), patch.object(maintenance, "save_body"), \
                patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0)) as run, \
                patch.object(subprocess, "check_output", side_effect=["commit", "user@example.org", "versions/matrix.json"]):
            with self.assertRaisesRegex(ValueError, "manual changes"):
                maintenance.push_candidate("v2", "test")
            self.assertFalse(any(c.args[0][1] in ("switch", "merge", "add", "commit", "push")
                                 for c in run.call_args_list))

    def test_release_without_any_loader_yields_an_issue_not_an_empty_job(self):
        def refresh(args, check):
            if args[-1] == "refresh":
                self.matrix["releases"]["26.99"] = {"sha1": "new"}
                release.MATRIX.write_text(json.dumps(self.matrix))

        env = {"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/heads/v2", "BASE_BRANCH": "v2",
               "DISCOVER_RESULT": "success", "GITHUB_OUTPUT": "outputs"}
        with patch.dict(os.environ, env), patch.object(subprocess, "run", side_effect=refresh), \
                patch.object(maintenance, "issue") as issue, patch.object(maintenance, "push_candidate") as push:
            maintenance.prepare()
            maintenance.propose()
        self.assertEqual(Path("outputs").read_text().strip(), "changed=false")
        self.assertEqual(issue.call_args.args[0], "loaders")
        self.assertIn("26.99", issue.call_args.args[2])
        push.assert_not_called()

    def test_upstream_patch_is_checked_without_changing_source(self):
        upstream.BASE.parent.mkdir()
        upstream.BASE.write_text(json.dumps({"repository": upstream.REPOSITORY, "branch": "main", "commit": "a" * 40}))
        file = Path("settings.gradle.kts")
        file.write_bytes(b"v1\n")
        change = b"--- a/settings.gradle.kts\n+++ b/settings.gradle.kts\n@@ -1 +1 @@\n-v1\n+v2\n"
        result = [b"b" * 40, b"settings.gradle.kts\x00src/demo.java\x00", change]
        with patch.object(upstream, "git", side_effect=result), patch.object(upstream, "versions", return_value=set()):
            data = upstream.check("local")
        self.assertEqual(data["clean"], ["settings.gradle.kts"])
        self.assertEqual(file.read_text(), "v1\n")
        self.assertEqual((upstream.OUT / "candidate.patch").read_bytes(), change)

    def test_marking_upstream_requires_reviewed_sha(self):
        upstream.BASE.parent.mkdir()
        upstream.OUT.mkdir(parents=True)
        upstream.BASE.write_text(json.dumps({"commit": "a" * 40}))
        (upstream.OUT / "upstream.json").write_text(json.dumps({"base": "a" * 40, "head": "b" * 40}))
        with self.assertRaises(ValueError):
            upstream.mark_integrated("c" * 40)
        upstream.mark_integrated("b" * 40)
        self.assertEqual(json.loads(upstream.BASE.read_bytes())["commit"], "b" * 40)


class Automation(unittest.TestCase):
    def test_batched_matrix_has_exactly_one_job_per_target_and_fits_actions(self):
        for count in (1, 128, 1000, 1440):
            rows = {f"id{i}": {"java": (8, 16, 17, 21, 25)[i % 5]} for i in range(count)}
            groups = ci.batches(rows)["include"]
            self.assertLessEqual(len(groups), 256)
            keys = []
            for group in groups:
                self.assertLessEqual(group["minutes"], 360)
                self.assertGreater(group["minutes"], len(group["targets"].split()) * 55)
                for key in group["targets"].split():
                    self.assertEqual(rows[key]["java"], group["jdk"])
                    keys.append(key)
            self.assertCountEqual(keys, rows)
        with self.assertRaisesRegex(ValueError, "Cannot dispatch"):
            ci.batches({f"id{i}": {"java": 25} for i in range(256 * 6 + 1)})

    def test_excludes_demo_files_and_path_traversal(self):
        for name in ("src/main/java/ModTemplate.java", "versions/datagen/recipe.json",
                     "stonecutter.properties.toml", "gradle/../../secrets.properties", "/tmp/foo.gradle",
                     "gradle/wrapper/gradle-wrapper.jar"):
            self.assertFalse(upstream.infrastructure(name))
        for name in ("build-logic/src/main/kotlin/Utils.kt", ".github/workflows/build.yml",
                     "gradle/libs.versions.toml", "settings.gradle.kts", "build.fabric.gradle.kts"):
            self.assertTrue(upstream.infrastructure(name))


if __name__ == "__main__":
    unittest.main()
