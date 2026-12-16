import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
import zipfile

import integration_catalog as catalog
import integration_smoke
import matrix
import vanish119


def artifact(name, version, value=b"fixture"):
    filename = name + "-" + version + ".jar"
    return dict(id=name, version=version, channel="release", filename=filename,
                url="https://cdn.modrinth.com/data/test/versions/test/" + filename,
                sha1=hashlib.sha1(value).hexdigest())


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        self.row = {"id": "1.20.1-fabric", "integrations": {"placeholder": "2.1.3"}}
        self.other = {"id": "1.20.1-forge", "integrations": {"placeholder": None}}
        self.data = {"targets": [self.row, self.other]}
        early = artifact("luckperms", "v5.4.9-fabric")
        early["dependencies"] = [artifact("fabric-api", "0.90.0+1.20.1", b"api")]
        late = artifact("luckperms", "v5.4.102-fabric", b"102")
        team = artifact("ftbteams", "2001.1.1-build.1", b"ftb")
        catalog.apply(self.data, {"luckperms": {self.row["id"]: [late, early]},
                                  "ftbteams": {self.other["id"]: [team]}})
        self.files = catalog.profiles(self.data, self.row, "luckperms")

    def test_pb4_legacy_github_releases_are_pinned_to_filename_version_and_hash(self):
        file = catalog.legacy_asset("0.3.0")
        self.assertEqual(file["filename"], "fabric-placeholder-api-0.3.0.jar")
        catalog.validate_file(file["sha1"], file)
        for change in (dict(sha1="0" * 40), dict(filename="other.jar"), dict(id="vanish"),
                       dict(version="0.1.0"), dict(url=file["url"].replace("Patbox", "other"))):
            modified = dict(file, **change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                catalog.validate_file(modified["sha1"], modified)

    def test_broken_vanish_artifacts_are_excluded_before_install(self):
        examples = (
            ("1.5.3+1.20.5", "75a0cfbe2ea32a2772d64686660ad0bce9401163"),
            ("1.6.3+1.21.1", "24a58cdfc85d8768d62a83cd1b69cd88e9eaa40f"),
        )
        for version, sha1 in examples:
            broken = artifact("vanish", version)
            broken.update(sha1=sha1, dependencies=[artifact("fabric-api", "0.97.8", b"fabric")])
            broken["url"] = broken["url"].replace("/data/test/", "/data/UL4bJFDY/")
            game = version.split("+")[1]
            row = dict(id=f"{game}-quilt", loader="quilt", minecraft=game, integrations={})
            with self.subTest(version=version), self.assertRaisesRegex(ValueError, "Incompatible integration"):
                catalog.apply({"targets": [row]}, {"luckperms": {}, "ftbteams": {}, "placeholder": {},
                                                   "vanish": {row["id"]: [broken]}})

    def test_vanish_167_requires_its_exact_official_apis(self):
        supplemental = [dict(api, sha1=digest) for digest, api in catalog.VANISH_167_APIS.items()]
        main = artifact("vanish", "1.6.7+26.1")
        main.update(sha1=catalog.VANISH_167,
                    url=main["url"].replace("/data/test/", "/data/UL4bJFDY/"))
        row = dict(id="26.1-fabric", loader="fabric", minecraft="26.1", integrations={})
        fabric = artifact("fabric-api", "0.161.2+26.1", b"fabric")
        data = {"targets": [row]}
        histories = {"luckperms": {}, "ftbteams": {}, "placeholder": {}, "vanish": {row["id"]: [main]}}
        main["dependencies"] = [fabric, *supplemental]
        catalog.apply(data, histories)
        main["dependencies"].pop()
        with self.assertRaisesRegex(ValueError, "Incorrect Vanish dependencies"):
            catalog.apply(data, histories)
        file = dict(supplemental[0], url=supplemental[0]["url"].replace("maven.nucleoid.xyz", "example.org"))
        with self.assertRaisesRegex(ValueError, "Invalid integration artifact"):
            catalog.validate_file(file["sha1"], file)

    def test_vanish_119_backport_is_pinned_to_the_game_and_fabric_api(self):
        row = dict(id="1.19-quilt", loader="quilt", minecraft="1.19",
                   integrations=dict.fromkeys(catalog.MODS))
        api = dict(artifact("fabric-api", "0.58.0+1.19"), sha1=vanish119.FABRIC_API_SHA1)
        file = dict(id="vanish", version=vanish119.VERSION, channel="backport", filename=vanish119.FILENAME,
                    url=vanish119.SOURCE_URL, sha1=vanish119.SHA1, dependencies=[api])
        catalog.apply({"targets": [row]}, {"vanish": {row["id"]: [file]}})
        self.assertEqual(row["integrations"]["vanish"], vanish119.VERSION)
        for game, digest in (("1.19.1", vanish119.FABRIC_API_SHA1), ("1.19", "0" * 40)):
            with self.subTest(game=game, digest=digest), self.assertRaisesRegex(ValueError, "Vanish 1.19 backport"):
                target = dict(row, minecraft=game)
                wrong = dict(file, dependencies=[dict(api, sha1=digest)])
                catalog.apply({"targets": [target]}, {"vanish": {target["id"]: [wrong]}})

    def test_vanish_particle_injection_conflict_stays_specific_to_1214(self):
        digest = "9a549a5eebd2d5e279858940212f4de8f42f558b"
        self.assertFalse(catalog.vanish_conflicts("1.21.2", digest))
        self.assertFalse(catalog.vanish_conflicts("1.21.3", digest))
        self.assertTrue(catalog.vanish_conflicts("1.21.4", digest))

    def test_pb4_neoforge_uses_the_port_with_named_api_and_quilt_accepts_fabric(self):
        def candidate(project, loader, version):
            file = artifact("placeholder", version, loader.encode())
            url = file["url"].replace("/data/test/", f"/data/{project}/")
            return dict(project_id=project, status="listed", game_versions=["1.21.11"], loaders=[loader],
                        version_type="release", version_number=version,
                        files=[dict(url=url, filename=file["filename"], hashes=dict(sha1=file["sha1"]))])

        rows = [dict(id="1.21.11-" + loader, loader=loader, minecraft="1.21.11", loaderVersion="21.11.1",
                     mappings="mojang", java=21, integrations={}) for loader in ("neoforge", "quilt", "forge")]
        sources = {"placeholder": [candidate("eXts2L7r", "fabric", "2.9.0+1.21.11")],
                   "placeholder-neoforge": [candidate("DId6OAYY", "neoforge", "2.9.0+1.21.11+neoforge")],
                   "vanish": [{"project_id": "unrelated"}]}
        jar = self.root / "fixture.jar"
        with zipfile.ZipFile(jar, "w"):
            pass

        def inspect(item):
            neo = item["version"].endswith("neoforge")
            return ("placeholder_api_neoforge" if neo else "placeholder-api", item["version"], {},
                    "neoforge" if neo else "fabric", 21, True)

        with patch("luckperms_versions.checked_jar", return_value=jar), \
                patch("ftbteams_versions.inspect", side_effect=inspect), \
                patch.object(catalog, "api_matches", return_value=True) as matches:
            histories = catalog.modrinth_histories(rows, sources)
        self.assertEqual([call.args[1:] for call in matches.call_args_list],
                         [("placeholder", 2, False), ("placeholder", 2, True)])
        data = {"targets": rows}
        catalog.apply(data, {**histories, "luckperms": {}, "ftbteams": {}})
        self.assertEqual([row["integrations"]["placeholder"] for row in rows],
                         ["2.9.0+1.21.11+neoforge", "2.9.0+1.21.11", None])
        neo = data["integrationFiles"][rows[0]["profiles"]["placeholder"][0]["jar"]]
        neo["url"] = neo["url"].replace("DId6OAYY", "eXts2L7r")
        with self.assertRaisesRegex(ValueError, "Incompatible integration"):
            catalog.validate(data)

    def test_minimum_is_numeric_and_loader_specific(self):
        self.assertEqual(self.row["integrations"], dict(placeholder="2.1.3", luckperms="5.4.9", ftbteams=None))
        self.assertIsNone(self.other["integrations"]["luckperms"])
        self.assertEqual(self.other["integrations"]["ftbteams"], "2001.1.1-build.1")
        self.assertLess(catalog.version_key("1605.1.0-build.9"), catalog.version_key("1605.1.0-build.10"))
        self.assertEqual(self.files[0]["dependencies"][0]["id"], "fabric-api")
        self.assertEqual(catalog.select(self.files, "minimum"), self.files[:1])
        self.assertEqual(catalog.select(self.files, "latest"), self.files[-1:])
        self.assertEqual(catalog.select(self.files, "5.4.9"), self.files[:1])
        self.assertEqual(catalog.select(self.files, "5.4.10"), [])
        self.assertEqual(catalog.select(self.files[:1], "bounds"), self.files[:1])

    def test_client_marker_applies_only_to_the_affected_bound(self):
        self.row.update(loader="forge")
        self.row["profiles"]["luckperms"][0]["client"] = "forge-luckperms"
        label = catalog.describe(self.data, self.row, {}, "luckperms")
        self.assertEqual(label, "· 5.4.9 ‡ … · 5.4.102 (0/2)")

    def test_reject_mismatch_duplicate_and_unsafe_jar(self):
        for change in (
            lambda row: row["integrations"].update(luckperms="5.4.102"),
            lambda row: row["profiles"]["luckperms"].reverse(),
            lambda row: row["profiles"]["luckperms"].append(row["profiles"]["luckperms"][0]),
            lambda row: row["profiles"]["luckperms"][0].update(client="fabric-registry-sync"),
            lambda row: row["profiles"]["luckperms"][0]["dependencies"].append(self.files[1]["sha1"]),
        ):
            data = copy.deepcopy(self.data)
            change(data["targets"][0])
            with self.assertRaises(ValueError):
                catalog.validate(data)
        for bad in ({"url": "https://invalid.example/x.jar"}, {"filename": "../x.jar"}, {"sha1": "bad"}):
            with self.assertRaises(ValueError):
                catalog.install(dict(self.files[0], **bad), self.root, self.fail)

    def test_install_checks_corrupt_download_and_cached_file(self):
        with patch.object(catalog, "CACHE", self.root / "cache"):
            with self.assertRaisesRegex(ValueError, "Checksum"):
                catalog.install(self.files[0], self.root, Mock(return_value=b"corrupt"))
            download = Mock(return_value=b"fixture")
            for name in ("one", "two"):
                (self.root / name).mkdir()
                catalog.install(self.files[0], self.root / name, download)
            download.assert_called_once()
            cached = next(catalog.CACHE.glob("*/*.jar"))
            cached.write_bytes(b"corrupt")
            catalog.install(self.files[0], self.root, download)
            self.assertEqual(download.call_count, 2)
            self.assertEqual(cached.read_bytes(), b"fixture")

    def test_only_matching_complete_results_are_passing(self):
        file = self.files[0]
        ref = catalog.identity(self.row, file, "a" * 64)
        report = dict(build=True, sha256=ref["sha256"])
        evidence = dict(ref, startup=True, commands=True, functional=True, shutdown=True)
        path = self.root / (catalog.report_name(self.row, file) + ".json")

        def check(**updates):
            matrix.write(path, json.dumps(dict(evidence, **updates)))
            return catalog.results(self.data, self.row, report, self.root)

        self.assertEqual(check(), {"luckperms": {"5.4.9": True}})
        for step in ("functional", "commands", "startup", "shutdown"):
            self.assertEqual(check(**{step: False}), {"luckperms": {"5.4.9": False}})
        self.assertEqual(check(sha256="b" * 64), {})
        self.assertEqual(check(dependencies=[]), {})
        self.assertEqual(check(modSha1="c" * 40), {})
        self.assertEqual(check(client="fabric-registry-sync"), {})

    def test_joint_minima_require_both_files_and_independent_evidence(self):
        digest = "f" * 64
        self.row["profiles"]["ftbteams"] = self.other["profiles"]["ftbteams"]
        first = self.files[0]
        second, = catalog.profiles(self.data, self.row, "ftbteams")
        record = dict(catalog.identity(self.row, first, digest), startup=True, commands=True, functional=True,
                      shutdown=True, also=catalog.identity(self.row, second, digest))
        reports = self.root / "compatibility"
        matrix.write(reports / (self.row["id"] + ".json"),
                     json.dumps(dict(id=self.row["id"], build=True, sha256=digest)))
        output = self.root / "integrations"
        path = output / (catalog.report_name(self.row, first, second) + ".json")

        def result(**changes):
            matrix.write(path, json.dumps(dict(record, **changes)))
            return matrix.read_reports(self.data, reports)[self.row["id"]]

        self.assertIs(result()["minimumPair"], True)
        self.assertNotIn("integrations", result())
        self.assertIs(result(shutdown=False)["minimumPair"], False)
        self.assertNotIn("minimumPair", result(also=dict(record["also"], client="neoforge-ftbteams")))
        self.assertNotIn("minimumPair", result(also=dict(record["also"], dependencies=["0" * 40])))
        self.assertNotIn("minimumPair", result(dependencies=[]))
        self.assertNotIn("minimumPair", result(sha256="b" * 64))

    def test_registry_sync_requires_matching_client_and_fabric_api(self):
        row = self.other
        row.update(id="1.21.11-quilt", loader="quilt")
        profile = row["profiles"]["ftbteams"][0]
        profile["client"] = "fabric-registry-sync"
        with self.assertRaisesRegex(ValueError, "client requirements"):
            catalog.validate(self.data)
        profile["dependencies"].append(self.files[0]["dependencies"][0]["sha1"])
        catalog.validate(self.data)
        file, = catalog.profiles(self.data, row, "ftbteams")
        report = dict(build=True, sha256="d" * 64)
        checks = dict(catalog.identity(row, file, report["sha256"]),
                      startup=True, commands=True, functional=True, shutdown=True)
        path = self.root / (catalog.report_name(row, file) + ".json")
        matrix.write(path, json.dumps(checks))
        self.assertEqual(catalog.results(self.data, row, report, self.root),
                         {"ftbteams": {file["version"]: True}})
        self.assertEqual(checks.pop("client"), "fabric-registry-sync")
        matrix.write(path, json.dumps(checks))
        self.assertEqual(catalog.results(self.data, row, report, self.root), {})

    def test_resume_rechecks_failed_or_stale_profiles(self):
        digest = "d" * 64
        report = dict(build=True, sha256=digest, startup=True, functional=True)
        for file in self.files:
            record = dict(catalog.identity(self.row, file, digest), startup=True, commands=True,
                          functional=file is self.files[0], shutdown=True)
            matrix.write(self.root / (catalog.report_name(self.row, file) + ".json"), json.dumps(record))
        with patch.object(integration_smoke, "REPORTS", self.root):
            def pending():
                return integration_smoke.pending(self.data, self.row, report, self.files, True)
            self.assertEqual(pending(), (self.files[1:], False))
            report["functional"] = False
            self.assertEqual(pending(), (self.files[1:], True))
            report["sha256"] = "e" * 64
            self.assertEqual(pending(), (self.files, True))
