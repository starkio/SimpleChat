"""Offline release selection and descriptor regression checks for LuckPerms."""
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import luckperms_versions as lp


def target(mc="1.20.1", loader="fabric", version="0.20.1", java=17):
    return dict(id=f"{mc}-{loader}", minecraft=mc, loader=loader, loaderVersion=version, java=java)


def release(version, game="1.20.1", loader="fabric", project=lp.LP, channel="release"):
    sha = hashlib.sha1(version.encode()).hexdigest()
    filename = f"fixture-{version}.jar"
    file = {"url": f"https://cdn.modrinth.com/data/{project}/versions/test/{filename}",
            "filename": filename, "hashes": {"sha1": sha}, "primary": False}
    return dict(id=version, project_id=project, version_type=channel, status="listed",
                date_published="2026-01-01", version_number=version, loaders=[loader],
                game_versions=[game], dependencies=[], files=[file])


class Versions(unittest.TestCase):
    def setUp(self):
        self.addCleanup(lp.releases.cache_clear)
        self.addCleanup(lp._fabric_api.cache_clear)
        self.addCleanup(lp.api_constraints.cache_clear)
        self.records = {}
        downloader = patch.object(lp.matrix, "download", side_effect=self.download)
        self.network = downloader.start()
        self.addCleanup(downloader.stop)

    def download(self, url):
        return json.dumps(self.records[url.split("/")[-2]]).encode()

    def test_no_guessing_between_patch_releases_or_unrelated_platforms(self):
        self.records[lp.LP] = [release("5.4.88", loader="forge"), release("5.4.99", loader="bukkit"),
                               release("5.4.101", loader="forge"), release("5.4.9", loader="forge"),
                               release("5.4.5", loader="forge", channel="beta")]
        forge = target(loader="forge", version="47.4.29")
        neo = target(loader="neoforge", version="47.1.106")
        neo["artifact"] = "net.neoforged:forge:1.20.1-47.1.106"
        other = target("1.20.2", "neoforge", "20.2.86")
        bad_loader = target("1.20", "forge", "39.0")
        result = lp.discover({r["id"]: r for r in [forge, neo, other, bad_loader]})
        self.assertEqual([f["version"] for f in result[forge["id"]]], ["5.4.9", "5.4.88", "5.4.101"])
        self.assertEqual(result[neo["id"]], result[forge["id"]])
        self.assertEqual(result[other["id"]], [])
        self.assertEqual(result[bad_loader["id"]], [])

    def test_legacy_curseforge_files_only_use_beta_as_fallback(self):
        row = target("1.18.2", "forge", "40.3.12")
        self.records[lp.LP] = [release("5.3.9", game="1.16.5")]
        old = lp.discover([row])[row["id"]]
        self.assertEqual([r["version"] for r in old], ["5.4.25", "5.4.26"])
        self.assertTrue(all(r["channel"] == "beta" for r in old))
        self.assertIn("/3828/99/", old[1]["url"])
        row["loaderVersion"] = "40.1.19"
        self.assertEqual(lp.discover([row])[row["id"]], [])

    def test_neoforge_login_fixes_are_limited_to_the_affected_game_versions(self):
        self.records[lp.LP] = [
            release("v5.4.139-neoforge", "1.21.1", "neoforge"),
            release("v5.4.140-neoforge", "1.21.1", "neoforge"),
            release("v5.4.145-neoforge", "1.21.3", "neoforge"),
            release("v5.4.149-neoforge", "1.21.3", "neoforge"),
            release("v5.4.139-forge", "1.21.1", "forge")]
        excluded = []
        result = lp.discover([target("1.21.1", "neoforge", "21.1.268", 21),
                              target("1.21.3", "neoforge", "21.3.96", 21),
                              target("1.21.1", "forge", "52.1.21", 21)], excluded=excluded)
        self.assertEqual([v["version"] for v in result["1.21.1-neoforge"]],
                         ["v5.4.139-neoforge", "v5.4.140-neoforge"])
        self.assertEqual(result["1.21.3-neoforge"][0]["version"], "v5.4.145-neoforge")
        self.assertEqual(result["1.21.1-forge"][0]["version"], "v5.4.139-forge")
        self.assertEqual(excluded, [])
        self.assertEqual(lp.incompatibility("neoforge", "1.21.4", (5, 4, 139)), lp.LOGIN_HANG)
        self.assertEqual(lp.incompatibility("neoforge", "1.21.4", (5, 4, 145)), lp.LOGIN_CRASH)

    def test_neoforge_api_changes_and_1214_exception_require_exact_file(self):
        alternate = release("v5.4.158-neoforge", "1.21.5", "neoforge")
        self.records[lp.LP] = [release("v5.4.150-neoforge", "1.21.4", "neoforge"), alternate,
                               release("v5.5.0-neoforge", "1.21.5", "neoforge"),
                               release("v5.5.85-neoforge", "26.3", "neoforge"),
                               release("v5.5.87-neoforge", "26.3", "neoforge")]
        def versions(game, loader):
            row = target(game, "neoforge", loader)
            return [lp.numbers(f["version"]) for f in lp.discover([row])[row["id"]]]
        self.assertEqual(versions("1.21.4", "21.4.83-beta"), [(5, 4, 150)])
        self.assertEqual(versions("1.21.4", "21.4.84-beta"), [])
        alternate["files"][0]["hashes"]["sha1"] = lp.NEO_1214
        lp.releases.cache_clear()
        self.assertEqual(versions("1.21.4", "21.4.161"), [(5, 4, 158)])
        self.assertEqual(versions("1.21.5", "21.5.6-beta")[0], (5, 4, 158))
        self.assertEqual(versions("1.21.5", "21.5.7-beta"), [(5, 5, 0)])
        self.assertEqual(versions("26.3", "26.3.0.36-beta")[0], (5, 5, 85))
        self.assertEqual(versions("26.3", "26.3.0.37-beta"), [(5, 5, 87)])

    def test_neoforge_1205_1206_only_accept_specific_resource_location_bridge_files(self):
        tagged = release("v5.4.149-neoforge", "1.21.3", "neoforge")
        tagged["files"][0]["hashes"]["sha1"] = "b2c9998b51fe1dcfdff85caac58874c20fa9e6c0"
        latest = release("v5.4.150-neoforge", "1.21.4", "neoforge")
        latest["files"][0]["hashes"]["sha1"] = "fe155d730150d7ee4d707916ed23efe99fdeaac3"
        self.records[lp.LP] = [
            tagged, latest, release("v5.4.149-neoforge", "1.21.3", "neoforge"),
            release("v5.4.145-neoforge", "1.21.3", "neoforge")]
        for game, version, expected in (
                ("1.20.4", "20.4.253", []),
                ("1.20.5", "20.5.20-beta", []),
                ("1.20.5", "20.5.21-beta", [lp.NEO_54149, lp.NEO_54150]),
                ("1.20.6", "20.6.143", []),
                ("1.20.6", "20.6.144", [lp.NEO_54149, lp.NEO_54150])):
            with self.subTest(game=game, version=version):
                row = target(game, "neoforge", version, 21)
                files = lp.discover([row])[row["id"]]
                self.assertEqual([f["sha1"] for f in files], expected)

    def test_1212_only_accepts_verified_1213_files(self):
        fabric = release("v5.4.145-fabric", "1.21.3", "fabric")
        neo = release("v5.4.149-neoforge", "1.21.3", "neoforge")
        fabric["files"][0]["hashes"]["sha1"] = "fd2588b3588bfd0ef7a18fb20037abeafced4e18"
        neo["files"][0]["hashes"]["sha1"] = "b2c9998b51fe1dcfdff85caac58874c20fa9e6c0"
        self.records[lp.LP] = [fabric, neo, release("v5.4.145-fabric", "1.21.3", "fabric"),
                               release("v5.4.149-neoforge", "1.21.3", "neoforge")]
        rows = [target("1.21.2", "fabric"), target("1.21.2", "quilt", "0.30.2"),
                target("1.21.2", "neoforge", "21.2.1-beta")]
        with patch.object(lp, "fabric_api", return_value={"id": "fabric-api"}):
            catalog = lp.discover(rows)
        for row, record in zip(rows, (fabric, fabric, neo)):
            self.assertEqual([v["sha1"] for v in catalog[row["id"]]], [record["files"][0]["hashes"]["sha1"]])

    def test_repackaged_incomplete_login_task_is_rejected(self):
        child, parent = io.BytesIO(), io.BytesIO()
        with zipfile.ZipFile(child, "w") as jar:
            jar.writestr("me/lucko/luckperms/neoforge/util/AsyncConfigurationTask.class",
                         b"start whenCompleteAsync join")
        with zipfile.ZipFile(parent, "w") as jar:
            jar.writestr("luckperms-neoforge.jarinjar", child.getvalue())
        with zipfile.ZipFile(parent) as jar:
            lp.verify_neoforge_login(jar, lp.LOGIN_HANG)
            with self.assertRaisesRegex(ValueError, "finishCurrentTask"):
                lp.verify_neoforge_login(jar)

    def test_forge_login_crash_is_pinned_to_the_published_binary(self):
        required = release("v5.4.139-forge", "1.21.1", "forge")
        required["files"][0]["hashes"]["sha1"] = "0ffa0008c047b9890e58b74791c0d9ba32a4a8e5"
        self.records[lp.LP] = [required, release("v5.4.139-forge", "1.21.1", "forge"),
                               release("v5.4.158-forge", "1.21.5", "forge")]
        catalog = lp.discover([target("1.21.1", "forge", "52.1.21", 21),
                               target("1.21.5", "forge", "55.0.1", 21)])
        tagged, = [item for item in catalog["1.21.1-forge"] if "client" in item]
        self.assertEqual(tagged["sha1"], required["files"][0]["hashes"]["sha1"])
        self.assertEqual(tagged["client"], "forge-luckperms")
        self.assertEqual(len(catalog["1.21.5-forge"]), 1)

    def test_120_forge_unmapped_artifact_does_not_remove_the_adapter(self):
        broken = release("v5.4.83-forge", "1.20", "forge")
        broken["files"][0]["hashes"]["sha1"] = lp.FORGE_120_DEV
        self.records[lp.LP] = [broken, release("v5.4.88-forge", "1.20", "forge")]
        excluded = []
        found = lp.discover([target("1.20", "forge", "46.0.14")], excluded=excluded)
        self.assertEqual([r["version"] for r in found["1.20-forge"]], ["v5.4.88-forge"])
        self.assertEqual(excluded[0]["reason"], lp.FORGE_UNMAPPED)

    def test_forge_srg_login_call_needs_legacy_runtime(self):
        child, parent = io.BytesIO(), io.BytesIO()
        prefix = "me/lucko/luckperms/forge/"
        with zipfile.ZipFile(child, "w") as jar:
            jar.writestr(prefix + "LPForgePlugin.class", b"")
            jar.writestr(prefix + "messaging/PluginMessageMessenger.class", b"")
        with zipfile.ZipFile(parent, "w") as jar:
            jar.writestr(prefix + "capabilities/UserCapability.class", b"m_339182_")
            jar.writestr("luckperms-forge.jarinjar", child.getvalue())
        with zipfile.ZipFile(parent) as jar:
            lp.verify_forge_login(jar, "49.2.13")
            lp.verify_forge_login(jar, "52.1.21", alias=True)
            with self.assertRaisesRegex(ValueError, "m_339182_"):
                lp.verify_forge_login(jar, "52.1.21")

    def test_forge_mandatory_channel_differs_from_lazy_and_optional_channels(self):
        for plugin, builder, required in [(b"", b"", False), (b"registerChannel", b"", True),
                                          (b"registerChannel", b"optional", False)]:
            child, parent = io.BytesIO(), io.BytesIO()
            prefix = "me/lucko/luckperms/forge/"
            with zipfile.ZipFile(child, "w") as jar:
                jar.writestr(prefix + "LPForgePlugin.class", plugin)
                jar.writestr(prefix + "messaging/PluginMessageMessenger.class",
                             b"luckperms:update eventNetworkChannel " + builder)
            with zipfile.ZipFile(parent, "w") as jar:
                jar.writestr("luckperms-forge.jarinjar", child.getvalue())
            with zipfile.ZipFile(parent) as jar:
                if required:
                    lp.verify_forge_login(jar, "52.1.21", client="forge-luckperms")
                    with self.assertRaisesRegex(ValueError, "luckperms:update"):
                        lp.verify_forge_login(jar, "52.1.21")
                else:
                    lp.verify_forge_login(jar, "52.1.21")

    def test_command_injection_failures_are_scoped_to_exact_game_and_loader(self):
        self.records[lp.LP] = [
            release(f"v5.4.{n}-fabric", game)
            for game, builds in {"1.19": [36, 46, 57, 60, 65, 66], "1.19.1": [46],
                                 "1.20.3": [111, 112, 113], "1.20.4": [112, 113]}.items()
            for n in builds]
        self.records[lp.LP].append(release("v5.4.112-forge", "1.20.4", "forge"))
        rows = [target(game, loader, "0.30.2") for loader in ("fabric", "quilt")
                for game in ("1.19", "1.19.1", "1.20.3", "1.20.4")]
        excluded = []
        dep = {"id": "fabric-api"}
        with patch.object(lp, "fabric_api", return_value=dep), patch.object(lp, "ftb_1203_fabric_api", return_value=dep):
            catalog = lp.discover([*rows, target("1.20.4", "forge", "49.0")], excluded=excluded)
        for loader in ("fabric", "quilt"):
            self.assertEqual([v["version"] for v in catalog["1.19-" + loader]], ["5.4.28", "v5.4.36-fabric"])
            self.assertEqual(catalog["1.19.1-" + loader][0]["version"], "v5.4.46-fabric")
            for game in ("1.20.3", "1.20.4"):
                self.assertEqual([v["version"] for v in catalog[f"{game}-{loader}"]], ["v5.4.113-fabric"])
        self.assertEqual(catalog["1.20.4-forge"][0]["version"], "v5.4.112-forge")
        reasons = [item["reason"] for item in excluded]
        self.assertEqual(reasons.count(lp.COMMAND_ARGUMENTS), 10)
        self.assertEqual(reasons.count(lp.COMMAND_CALLBACK), 6)

    def test_mixin_requires_matching_target_and_handler_even_if_refmap_is_correct(self):
        mixin = "me/lucko/luckperms/fabric/mixin/CommandManagerMixin"
        args = "Lcom/mojang/brigadier/ParseResults;Ljava/lang/String;"

        def verify(game, returns, suffix):
            target = f"Lnet/minecraft/class_2170;method_9249({args}){returns}"
            handler = f"({args}Lorg/spongepowered/asm/mixin/injection/callback/CallbackInfo{suffix};)V"
            source = io.BytesIO()
            with zipfile.ZipFile(source, "w") as jar:
                jar.writestr("luckperms-refmap.json", json.dumps({"mappings": {mixin: {"execute": target}}}))
                jar.writestr(mixin + ".class", handler)
            with zipfile.ZipFile(source) as jar:
                lp.verify_command_mixin(game, jar)

        with self.assertRaisesRegex(ValueError, "class_2168"):
            verify("1.19", "I", "Returnable")
        verify("1.19.1", "I", "Returnable")
        verify("1.20.2", "I", "Returnable")
        with self.assertRaisesRegex(ValueError, "CallbackInfoReturnable"):
            verify("1.20.3", "V", "Returnable")
        verify("1.20.4", "V", "")

    def test_quilt_1201_uses_the_same_fabric_api_as_ftbteams(self):
        self.records[lp.LP] = [release("v5.4.88-fabric")]
        self.records[lp.QFAPI] = [release("7.7.0+0.92.2-1.20.1", loader="quilt", project=lp.QFAPI),
                                  release("7.8.0-beta.1", loader="quilt", project=lp.QFAPI)]
        self.records[lp.FAPI] = [release("0.92.13+1.20.1", project=lp.FAPI)]
        result = lp.discover([target(loader="quilt", version="0.30.2"), target()])
        quilt = result["1.20.1-quilt"][0]
        self.assertEqual(quilt["version"], "v5.4.88-fabric")
        self.assertEqual(quilt["dependencies"], result["1.20.1-fabric"][0]["dependencies"])
        self.assertEqual(quilt["dependencies"][0]["version"], "0.92.13+1.20.1")
        self.assertEqual(result["1.20.1-fabric"][0]["dependencies"][0]["id"], "fabric-api")

    def test_quilt_120_uses_one_api_for_the_two_mods(self):
        self.records[lp.QFAPI] = [release("7.7.0", "1.20", loader="quilt", project=lp.QFAPI)]
        self.records[lp.FAPI] = [release("0.83.0+1.20", "1.20", project=lp.FAPI)]
        dep = lp.fabric_api("1.20", "quilt", row=target("1.20", "quilt", "0.30.2"))
        self.assertEqual((dep["id"], dep["version"]), ("fabric-api", "0.83.0+1.20"))

    def test_other_quilt_targets_can_still_select_a_stable_quilt_api(self):
        self.records[lp.QFAPI] = [release("7.7.0", "1.20.2", loader="quilt", project=lp.QFAPI),
                                  release("7.8.0-beta.1", "1.20.2", loader="quilt", project=lp.QFAPI)]
        dep = lp.fabric_api("1.20.2", "quilt", row=target("1.20.2", "quilt", "0.30.2"))
        self.assertEqual((dep["id"], dep["version"]), ("qfapi", "7.7.0"))

    def test_loader_uses_fabric_compatibility_level_and_falls_back_to_older_api(self):
        row = target("26.4", "quilt", "0.30.2", 25)
        self.records[lp.QFAPI] = [release("7.7.0", loader="quilt", project=lp.QFAPI)]
        self.records[lp.FAPI] = [release("0.169.4", "26.4", project=lp.FAPI),
                                 release("0.169.3", "26.4", project=lp.FAPI)]
        with patch.object(lp, "checked_jar"), patch.object(lp, "api_constraints", side_effect=[
                {"fabricloader": ">=0.20.0"}, {"fabricloader": ">=0.19.3", "minecraft": "~26.4-"}]):
            self.assertEqual(lp.fabric_api("26.4", "quilt", row=row)["version"], "0.169.3")
        self.assertFalse(lp.supports(row, {"java": ">=26"}))
        self.assertFalse(lp.supports(row, {"fabricloader": ">=0.20.0"}))
        self.assertTrue(lp.accepts("1.20.1", {"all": [">=1.20-", "<1.20.2-"]}))
        self.assertFalse(lp.accepts("1.20.2", ">=1.20- <1.20.2-"))

    def test_rejects_untrusted_urls_and_corrupt_cache(self):
        entry = release("5.4.88")
        item = lp.artifact(entry)
        entry["files"][0]["url"] = "https://example.org/test.jar"
        with self.assertRaises(ValueError):
            lp.artifact(entry)
        with tempfile.TemporaryDirectory() as tmp, patch.object(lp, "CACHE", Path(tmp)):
            path = lp.CACHE / item["sha1"] / item["filename"]
            path.parent.mkdir()
            path.write_bytes(b"not the expected file")
            with self.assertRaisesRegex(ValueError, "SHA-1 mismatch"):
                lp.checked_jar(item)
            self.network.assert_not_called()

    def test_cache_race_only_accepts_the_same_verified_file(self):
        data = b"expected jar data"
        item = {"sha1": hashlib.sha1(data).hexdigest(), "filename": "test.jar", "url": "fixture"}
        self.network.side_effect = None
        self.network.return_value = data
        for contents in (data, b"wrong bytes"):
            with self.subTest(valid=contents == data), tempfile.TemporaryDirectory() as tmp:
                cache = Path(tmp)
                expected = cache / item["sha1"] / item["filename"]

                def publish_first(staged, actual):
                    self.assertEqual(staged.read_bytes(), data)
                    actual.write_bytes(contents)
                    raise PermissionError("cache entry in use")

                with patch.object(lp, "CACHE", cache), patch.object(Path, "replace", publish_first):
                    if contents == data:
                        self.assertEqual(lp.checked_jar(item), expected)
                    else:
                        with self.assertRaises(PermissionError):
                            lp.checked_jar(item)
                self.assertEqual(list(expected.parent.iterdir()), [expected])

    def test_quilt_provides_nested_fabric_modules(self):
        child, parent = io.BytesIO(), io.BytesIO()
        with zipfile.ZipFile(child, "w") as jar:
            jar.writestr("quilt.mod.json", json.dumps({"quilt_loader": {
                "id": "quilted_fabric_api_base", "version": "7.7.0",
                "provides": [{"id": "fabric-api-base", "version": "0.4.31"}]}}))
        with zipfile.ZipFile(parent, "w") as jar:
            jar.writestr("META-INF/jars/child.jar", child.getvalue())
        with zipfile.ZipFile(parent) as jar:
            self.assertEqual(lp.modules(jar), {"quilted_fabric_api_base": "7.7.0", "fabric-api-base": "0.4.31"})

    def test_verify_all_reuses_files_but_records_each_pair_and_does_not_hide_errors(self):
        fabric = target()
        quilt = target(loader="quilt", version="0.30.2")
        api = dict(id="fabric-api", **lp.artifact(release("0.92.13", project=lp.FAPI)))
        candidate = dict(id="luckperms", **lp.artifact(release("5.4.88")), dependencies=[api])
        catalog = {r["id"]: [candidate] for r in (fabric, quilt)}
        with tempfile.TemporaryDirectory() as tmp, patch.object(lp, "REPORT", Path(tmp) / "versions.json"), \
                patch.object(lp, "checked_jar") as jar, patch.object(lp, "verify_api") as signatures, \
                patch.object(lp, "verify", side_effect=[None, ValueError("Missing module")]) as inspect, \
                patch("builtins.print"):
            self.assertFalse(lp.verify_all([fabric, quilt], catalog))
            records = json.loads((Path(tmp) / "luckperms-verification.json").read_bytes())
            self.assertEqual(jar.call_count, 2)
            signatures.assert_called_once()
            self.assertEqual(inspect.call_count, 2)
            self.assertTrue(records[0]["verified"])
            self.assertFalse(records[1]["verified"])
            self.assertEqual(records[1]["error"], "Missing module")
            self.assertEqual(records[1]["dependencies"], [api["sha1"]])


if __name__ == "__main__":
    unittest.main()
