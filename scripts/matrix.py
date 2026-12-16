#!/usr/bin/env python3
"""Generate SimpleChat's pinned target catalog. Network access is opt-in."""

import argparse
import hashlib
import http.client
import json
import re
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import integration_catalog

ROOT = Path(__file__).resolve().parents[1]
MATRIX = ROOT / "versions/matrix.json"
DOCS = ROOT / "docs/COMPATIBILITY.md"
MINIMUM = "1.16.5"
LOADERS = ("fabric", "forge", "neoforge", "quilt")
FORGE_EXCLUDED = {"1.17", "1.19.3", "1.20.2", "1.20.3", "1.20.5", "1.21.2"}
META = {"fabric": "https://meta.fabricmc.net/v2/versions",
        "quilt": "https://meta.quiltmc.org/v3/versions"}
QUILT_264_LOADER = "0.30.2"
QUILT_264_LIBRARIES_FROM = "26.4-pre-1"
QUILT_264_SERVER_LIBRARIES = {
    "net.fabricmc:sponge-mixin", "org.quiltmc:quilt-json5", "org.quiltmc:quilt-config", "org.quiltmc:quilt-loader",
    *(f"org.ow2.asm:asm{suffix}" for suffix in ("", "-analysis", "-commons", "-tree", "-util")),
}
SOURCES = {
    "mojang": "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json",
    "forge": "https://maven.minecraftforge.net/net/minecraftforge/forge/maven-metadata.xml",
    "forge-promotions": "https://files.minecraftforge.net/net/minecraftforge/forge/promotions_slim.json",
    "neo": "https://maven.neoforged.net/releases/net/neoforged/neoforge/maven-metadata.xml",
    "neo-legacy": "https://maven.neoforged.net/releases/net/neoforged/forge/maven-metadata.xml",
    "luckperms": "https://api.modrinth.com/v2/project/Vebnzrzj/version",
    "placeholder-neoforge": f"https://api.modrinth.com/v2/project/{integration_catalog.NEO_PLACEHOLDER}/version",
    **{mod: f"https://api.modrinth.com/v2/project/{project}/version"
       for mod, project in integration_catalog.FABRIC_PROJECTS.items()},
    **{f"{loader}-{name}": f"{url}/{name}" for loader, url in META.items() for name in ("game", "loader")},
    **{f"ftb-{loader}": f"https://maven.ftb.dev/releases/dev/ftb/mods/ftb-teams-{loader}/maven-metadata.xml"
       for loader in ("fabric", "forge", "neoforge")},
}


def download(url):
    request = urllib.request.Request(url, headers={"User-Agent": "starkio/SimpleChat (https://github.com/starkio/SimpleChat)"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=35) as response:
                return response.read()
        except (OSError, http.client.IncompleteRead) as exc:
            if attempt == 3 or isinstance(exc, urllib.error.HTTPError) and exc.code not in (408, 429, 500, 502, 503, 504):
                raise RuntimeError(f"{url} — {exc}") from exc
            time.sleep(2 ** attempt)


def source(name):
    url = SOURCES[name]
    data = download(url)
    if url.endswith(".xml"):
        versions = [node.text for node in ET.fromstring(data).findall("versioning/versions/version")]
        if not versions:
            raise ValueError(f"No Maven versions in {url}")
        return versions
    return json.loads(data)


def numbers(value):
    return tuple(map(int, value.split(".")))


def releases(manifest):
    result = {v["id"]: {"url": v["url"], "sha1": v["sha1"]} for v in manifest["versions"]
              if v["type"] == "release" and re.fullmatch(r"\d+\.\d+(?:\.\d+)?", v["id"])
              and numbers(v["id"]) >= numbers(MINIMUM)}
    if MINIMUM not in result or manifest["latest"]["release"] not in result:
        raise ValueError("Unexpected Mojang manifest or unsupported new version format")
    return dict(sorted(result.items(), key=lambda pair: numbers(pair[0])))


def game_info(item):
    mc, release = item
    if not release["url"].startswith("https://piston-meta.mojang.com/"):
        raise ValueError(f"Unexpected manifest URL for {mc}")
    data = download(release["url"])
    if hashlib.sha1(data).hexdigest() != release["sha1"]:
        raise ValueError(f"Mojang metadata checksum failed for {mc}")
    info = json.loads(data)
    if info["id"] != mc or info["type"] != "release":
        raise ValueError(f"Mismatched Mojang version {mc}")
    mapped = {"client_mappings", "server_mappings"} & info["downloads"].keys()
    if len(mapped) == 1 or (not mapped and numbers(mc) < (26, 1)):
        raise ValueError(f"Incomplete mapping data for {mc}")
    return info["javaVersion"]["majorVersion"], "mojang" if mapped else "unobfuscated"


def meta_loader(catalog, loader):
    # Fabric marks a single stable build. Quilt lists unsorted beta and final builds.
    versions = [row["version"] for row in catalog[f"{loader}-loader"]
                if row.get("stable", True) and re.fullmatch(r"\d+\.\d+\.\d+", row["version"])]
    return max(versions, key=numbers)


def check_profile(target):
    if "loaderLibrariesFrom" in target:
        server_profile(target)
        return
    loader, mc = target["loader"], target["minecraft"]
    url = f"{META[loader]}/loader/{mc}/{target['loaderVersion']}"
    profile = json.loads(download(url))
    if profile["loader"]["maven"] != target["artifact"]:
        raise ValueError(f"Unexpected loader for {url}")
    intermediary = profile.get("intermediary", {}).get("version")
    if target["mappings"] == "mojang":
        if intermediary != mc:
            raise ValueError(f"Unexpected intermediary for {url}")
    elif intermediary not in (None, "0.0.0"):
        raise ValueError(f"Check unobfuscated profile for {url}")


def valid_loader_library_source(target):
    return (target["loader"], target["minecraft"], target["loaderVersion"], target.get("mappings"),
            target.get("loaderLibrariesFrom")) == (
        "quilt", "26.4", QUILT_264_LOADER, "unobfuscated", QUILT_264_LIBRARIES_FROM)


def server_profile(target):
    direct_quilt = "loaderLibrariesFrom" in target
    if direct_quilt and not valid_loader_library_source(target):
        raise ValueError(f"Invalid loader libraries source: {target['id']}")
    source_version = target.get("loaderLibrariesFrom", target["minecraft"])
    url = f"{META[target['loader']]}/loader/{source_version}/{target['loaderVersion']}/server/json"
    profile = json.loads(download(url))
    coordinates = [lib["name"] for lib in profile["libraries"]]
    if profile["inheritsFrom"] != source_version or target["artifact"] not in coordinates:
        raise ValueError(f"Unexpected loader profile: {url}")
    if direct_quilt:
        libraries = {coordinate.rsplit(":", 1)[0] for coordinate in coordinates}
        if (libraries != QUILT_264_SERVER_LIBRARIES or len(libraries) != len(coordinates)
                or profile["mainClass"] != "org.quiltmc.loader.impl.launch.knot.KnotServer"):
            raise ValueError(f"Unexpected direct Quilt launcher libraries: {url}")
    return profile


def forge_version(versions, mc, promoted=None):
    builds = [v.split("-", 1)[1] for v in versions if v.startswith(mc + "-")
              and re.fullmatch(r"\d+\.\d+\.\d+", v.split("-", 1)[1])]
    return promoted if promoted in builds else max(builds, key=numbers, default=None)


def check_forge_coverage(data, versions):
    """Audit the existing pins independently of the catalog's unavailable flags."""
    pinned = {row["minecraft"]: row["loaderVersion"] for row in data["targets"] if row["loader"] == "forge"}
    errors = []
    for mc in data["releases"]:
        if mc in FORGE_EXCLUDED:
            if mc in pinned:
                errors.append(f"excluded target {mc}-forge")
            continue
        if mc in pinned:
            coordinate = f"{mc}-{pinned[mc]}"
            if coordinate not in versions:
                errors.append(f"{coordinate} is absent from Forge Maven")
        elif forge_version(versions, mc):
            errors.append(f"missing target {mc}-forge")
    if errors:
        raise ValueError(", ".join(errors))


def neo_prefix(mc):
    # https://docs.neoforged.net/docs/gettingstarted/versioning/
    major, minor, *patch = numbers(mc)
    return ("" if major == 1 else f"{major}.") + f"{minor}.{patch[0] if patch else 0}."


def neo_version(versions, mc):
    pattern = re.escape(neo_prefix(mc)) + r"\d+(-beta)?"
    builds = [v for v in versions if re.fullmatch(pattern, v)]
    # Some stable Minecraft releases only have a beta NeoForge build.
    return max(builds, key=lambda v: ("-" not in v, numbers(v.split("-")[0])), default=None)


def coordinate(loader, mc, version):
    if loader == "forge":
        return f"net.minecraftforge:forge:{mc}-{version}"
    if loader == "neoforge":
        if mc == "1.20.1":
            return f"net.neoforged:forge:{mc}-{version}"
        return f"net.neoforged:neoforge:{version}"
    return {"quilt": "org.quiltmc:quilt-loader:", "fabric": "net.fabricmc:fabric-loader:"}[loader] + version


def generate():
    import luckperms_versions
    import ftbteams_versions
    base = [k for k in SOURCES if k != "luckperms" and not k.startswith("ftb-")]
    with ThreadPoolExecutor(max_workers=5) as pool:
        catalog = dict(zip(base, pool.map(source, base)))
        games = releases(catalog["mojang"])
        available = {loader: {v["version"] for v in catalog[f"{loader}-game"]} for loader in META}
        latest = {loader: meta_loader(catalog, loader) for loader in META}
        targets = []
        for mc, (java, mappings) in zip(games, pool.map(game_info, games.items())):
            versions = {name: v for name, v in latest.items() if mc in available[name]}
            # Quilt Meta has no profile for the final 26.4. The verified direct
            # launcher uses only the official loader libraries from the pre-1 profile.
            direct_quilt = (mc == "26.4" and mappings == "unobfuscated" and "quilt" not in versions
                            and any(row["version"] == QUILT_264_LOADER for row in catalog["quilt-loader"]))
            if direct_quilt:
                versions["quilt"] = QUILT_264_LOADER
            promo = catalog["forge-promotions"]["promos"].get(mc + "-latest")
            if mc not in FORGE_EXCLUDED:
                versions["forge"] = forge_version(catalog["forge"], mc, promo)
            if mc == "1.20.1":
                versions["neoforge"] = forge_version(catalog["neo-legacy"], mc)
            elif numbers(mc) >= (1, 20, 2):
                versions["neoforge"] = neo_version(catalog["neo"], mc)
            games[mc]["unavailable"] = [name for name in LOADERS if not versions.get(name)]
            for loader in LOADERS:
                version = versions.get(loader)
                if version:
                    targets.append({"id": f"{mc}-{loader}", "minecraft": mc, "loader": loader, "loaderVersion": version,
                                    "artifact": coordinate(loader, mc, version), "java": java, "mappings": mappings,
                                    "integrations": {}})
                    if loader == "quilt" and direct_quilt:
                        targets[-1]["loaderLibrariesFrom"] = QUILT_264_LIBRARIES_FROM
        list(pool.map(check_profile, (target for target in targets if target["loader"] in META)))
    data = {"schema": 2, "sources": SOURCES, "releases": games, "targets": targets}
    permissions = luckperms_versions.discover(targets)
    if not luckperms_versions.verify_all(targets, permissions):
        raise ValueError("LuckPerms verification failed. Inspect build/luckperms-verification.json.")
    integration_catalog.apply(data, {"luckperms": permissions, "ftbteams": ftbteams_versions.discover(targets),
                                     **integration_catalog.modrinth_histories(targets, catalog)})
    return data


def validate(data):
    if data["schema"] != 2 or data["sources"] != SOURCES or MINIMUM not in data["releases"]:
        raise ValueError("Unknown schema, metadata source or baseline version")
    expected = set()
    for mc, release in data["releases"].items():
        if not re.fullmatch(r"\d+\.\d+(?:\.\d+)?", mc) or numbers(mc) < numbers(MINIMUM):
            raise ValueError(f"Not a stable target: {mc}")
        sha = release["sha1"]
        if not re.fullmatch(r"[a-f0-9]{40}", sha) or (
                release["url"] != f"https://piston-meta.mojang.com/v1/packages/{sha}/{mc}.json"):
            raise ValueError(f"Invalid Mojang package: {mc}")
        missing = set(release["unavailable"])
        if not missing <= set(LOADERS) or len(missing) != len(release["unavailable"]):
            raise ValueError(f"Invalid unavailable loaders: {mc}")
        if mc in FORGE_EXCLUDED and "forge" not in missing:
            raise ValueError(f"Excluded Forge target: {mc}")
        expected.update(f"{mc}-{loader}" for loader in LOADERS if loader not in missing)

    settings = {}
    for row in data["targets"]:
        mc, loader, version = row["minecraft"], row["loader"], row["loaderVersion"]
        key = row["id"]
        if key != f"{mc}-{loader}" or key not in expected:
            raise ValueError(f"Unknown or duplicate target: {key}")
        expected.remove(key)
        if loader == "neoforge" and mc != "1.20.1":
            valid_version = neo_version([version], mc) == version and numbers(mc) >= (1, 20, 2)
        else:
            valid_version = bool(re.fullmatch(r"\d+\.\d+\.\d+", version))
        if not valid_version or row["artifact"] != coordinate(loader, mc, version):
            raise ValueError(f"Invalid pinned loader or Maven coordinate: {key}")
        if "loaderLibrariesFrom" in row and not valid_loader_library_source(row):
            raise ValueError(f"Invalid loader libraries source: {key}")
        values = row["java"], row["mappings"]
        if (not isinstance(row["java"], int) or row["java"] < 8
                or row["mappings"] not in ("mojang", "unobfuscated") or settings.setdefault(mc, values) != values):
            raise ValueError(f"Inconsistent Java or mappings: {key}")
        integrations_map = row["integrations"]
        if set(integrations_map) != set(integration_catalog.MODS) or any(
                v is not None and (not re.fullmatch(r"[\w.\-+]+", v) or v.endswith("+") or "latest" in v.lower())
                for v in integrations_map.values()):
            raise ValueError(f"Invalid integration version: {key}")
    if expected:
        raise ValueError(f"Missing targets: {sorted(expected)}")
    if not data["targets"] or not set(data.get("verification", {})) <= {r["id"] for r in data["targets"]}:
        raise ValueError("Empty catalog or verification for unknown targets")
    integration_catalog.validate(data)
    by_key = {r["id"]: r for r in data["targets"]}
    for key, result in data.get("verification", {}).items():
        validate_result(key, result)
        if "minimumPair" in result and (
                type(result["minimumPair"]) is not bool or not result.get("sha256") or not result.get("build")
                or not all(by_key[key]["profiles"].get(mod) for mod in integration_catalog.PAIR)):
            raise ValueError(f"Stale or invalid joint integration result for {key}")
        for mod, checks in result.get("integrations", {}).items():
            versions = {f["version"] for f in integration_catalog.profiles(data, by_key[key], mod)}
            if (not versions or not result.get("sha256") or not result.get("build") or not checks
                    or not checks.keys() <= versions or any(type(v) is not bool for v in checks.values())):
                raise ValueError(f"Stale or unknown integration results for {key} {mod}")


STEPS = ("build", "startup", "functional")


def validate_result(key, result):
    if result["id"] != key or any(k in result and type(result[k]) is not bool for k in STEPS):
        raise ValueError(f"Invalid report for {key}")
    if result.get("build") is not True and any(result.get(k) for k in ("startup", "functional")):
        raise ValueError(f"Server checks without a successful build: {key}")
    if result.get("functional") is True and result.get("startup") is not True:
        raise ValueError(f"Chat checks without a successful server start: {key}")
    if "sha256" in result and not re.fullmatch("[a-f0-9]{64}", str(result["sha256"])):
        raise ValueError(f"Invalid JAR checksum: {key}")
    if not any(k in result for k in STEPS) and not result.get("reason"):
        raise ValueError(f"Empty result for {key}")


def read_reports(data, directory):
    if not directory.is_dir():
        raise ValueError(f"Missing report directory: {directory}")
    reports = {}
    for row in data["targets"]:
        key = row["id"]
        path = directory / (key + ".json")
        if path.is_file():
            report = json.loads(path.read_bytes())
            validate_result(key, report)
            reports[key] = {k: report[k] for k in ("id", *STEPS, "reason", "sha256") if k in report}
            integrations = directory.parent / "integrations"
            checks = integration_catalog.results(data, row, report, integrations)
            if checks:
                reports[key]["integrations"] = checks
            pair = integration_catalog.minimum_pair(data, row, report, integrations)
            if pair is not None:
                reports[key]["minimumPair"] = pair
    if not reports:
        raise ValueError(f"No matching target reports in {directory}")
    return reports


def preserve_results(old, new):
    # A loader update invalidates prior evidence for that target, not for the full matrix.
    prior = {row["id"]: row for row in old["targets"]}
    updated = {row["id"]: row for row in new["targets"]}
    removed = prior.keys() - updated.keys() - {f"{mc}-forge" for mc in FORGE_EXCLUDED}
    if removed or old["releases"].keys() - new["releases"].keys():
        raise ValueError(f"Refresh would remove existing targets, inspect upstream first: {sorted(removed)}")
    saved = {key: report for key, report in old.get("verification", {}).items()
             if updated.get(key) == prior[key] and
             old["releases"][prior[key]["minecraft"]]["sha1"] == new["releases"][prior[key]["minecraft"]]["sha1"]}
    if saved:
        new["verification"] = saved


def status(report):
    if not report:
        return "Not verified"
    if report.get("build") is not True:
        return "Blocked"
    if any(report.get(k) is False for k in (*STEPS, "minimumPair")) or any(
            False in checks.values() for checks in report.get("integrations", {}).values()):
        return "Partially tested"
    if report.get("functional"):
        return "Functional tests passed"
    if report.get("startup"):
        return "Server startup passed"
    return "Build passed"


def known_conflict(row, mod):
    """Only mark combinations with a reproduced failure, never a missing tag alone."""
    return mod == "vanish" and row["minecraft"] == "1.19" and row["loader"] in META


def render(data, reports):
    rows = data["targets"]
    missing_forge = [mc for mc, game in data["releases"].items()
                     if "forge" in game["unavailable"] and mc not in FORGE_EXCLUDED]
    lines = [
        "# SimpleChat Compatibility",
        "",
        "Run `python scripts/matrix.py docs` to generate this table from the [compatibility matrix](../versions/matrix.json).",
        "A loader version in the catalog indicates an available profile or Maven artifact.",
        "The release JAR, server startup, and chat behavior are verified separately.",
        "",
        f"The matrix covers {len(data['releases'])} Minecraft releases and {len(rows)} targets. " +
        ", ".join(f"{loader} — {sum(t['loader'] == loader for t in rows)}" for loader in LOADERS) + ".",
        "",
        "| Loader | Targets | Build and JAR ✓ | Server ✓ | Two-client chat ✓ |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for loader in (*LOADERS, None):
        keys = [t["id"] for t in rows if not loader or t["loader"] == loader]
        counts = [sum(reports.get(key, {}).get(step) is True for key in keys) for step in STEPS]
        lines.append("| " + " | ".join(map(str, [loader or "Total", len(keys), *counts])) + " |")
    lines.extend([
        "",
        "Each successful build includes core tests and tests against the game classes. "
        "The server check exercises `/simplechat`. The chat check uses two local profiles "
        "without client mods or online Microsoft authentication. "
        "[Verification steps](DEVELOPMENT.md#verifying-a-release-jar).",
        "",
        "## Loader Coverage",
        "",
        "The Java column is the bytecode target from the Minecraft manifest. "
        "See the [development guide](DEVELOPMENT.md) for the JDK that runs Gradle. "
        "Minecraft 26.1 and later ship unobfuscated class names. Earlier releases use Mojang mappings.",
        "A dash indicates that SimpleChat has no build for that Minecraft version and loader. "
        "The `-beta` suffix denotes a NeoForge beta for a stable Minecraft release.",
        "",
        "SimpleChat excludes Minecraft " + ", ".join(sorted(FORGE_EXCLUDED, key=numbers)) + " from its Forge builds.",
        "",
        ("At the time this matrix was generated, the [official Forge catalog](https://files.minecraftforge.net/net/minecraftforge/forge/) "
         "listed no releases for Minecraft " + ", ".join(missing_forge) + ". "
         if missing_forge else "") +
        "Run `python scripts/matrix.py check --forge` to verify the pinned Forge versions "
        "and coverage outside the exclusion list without modifying the catalog.",
        "",
        "| Minecraft | Java | Mappings | Fabric | Forge | NeoForge | Quilt |",
        "|---|---|---|---|---|---|---|",
    ])
    targets = {t["id"]: t for t in rows}
    for mc in reversed(data["releases"]):
        group = [targets.get(f"{mc}-{loader}", {}) for loader in LOADERS]
        game = next((t for t in group if t), {})
        values = [mc, str(game.get("java", "—")), game.get("mappings", "—"),
                  *(t.get("loaderVersion", "—") for t in group)]
        lines.append("| " + " | ".join(values) + " |")
    lines.extend([
        "",
        "## Checks and Optional Integrations",
        "",
        "✓ passed, ✗ failed, · unverified. "
        "The JAR, server, and chat checks run without third-party mods. "
        "Each integration lists the minimum and latest compatible versions for that target. "
        "Counts in parentheses show how many versions passed their two-client test out of all profiles in the catalog. "
        "The Together column shows a separate run with the minimum LuckPerms and FTB Teams versions installed together. "
        "Files are verified by hash. [Integration guide](INTEGRATIONS.md).",
        "",
        "“No profile” means there is no verified set of integration files for the target, so the JAR excludes the adapter. "
        "“Incompatible” marks a reproduced failure with specific releases. "
        "“No pair” means the combined test does not apply. "
        "NeoForge uses the Placeholder API NeoForge port. Quilt also tests PB4 files intended for Fabric. "
        "Loader versions and API signatures are checked separately. "
        "[Missing checks and limitations](INTEGRATIONS.md#why-a-check-is-missing).",
        "",
        "Client requirements are listed per third-party mod release. "
        "† denotes Fabric API registry sync, ‡ the Forge `luckperms:update` channel, "
        "and § the NeoForge FTB Teams channels. For intermediate versions, check the `client` field "
        "in `python scripts/matrix.py integrations <id>`. "
        "The Chat column records a vanilla protocol test against a clean server. "
        "The clients do not run SimpleChat. A `maven` label means the FTB file was verified separately "
        "for that Minecraft version without a matching CurseForge tag.",
        "",
        "| Target | JAR | Server | Chat | Status | LuckPerms | FTB Teams | Together | PB4 Placeholder API | Vanish |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ])
    issues = {}
    for row in rows:
        key = row["id"]
        result = reports.get(key, {})
        symbols = {True: "✓", False: "✗", None: "·"}
        marks = [symbols[result.get(k)] for k in STEPS]
        versions = []
        for mod in integration_catalog.MODS:
            if row["profiles"].get(mod):
                versions.append(integration_catalog.describe(data, row, result, mod))
            elif known_conflict(row, mod):
                versions.append("[Incompatible](INTEGRATIONS.md#why-a-check-is-missing)")
            else:
                versions.append("No profile")
        pair = all(row["profiles"].get(mod) for mod in integration_catalog.PAIR)
        versions.insert(2, symbols[result.get("minimumPair")] if pair else "No pair")
        lines.append("| " + " | ".join([key, *marks, status(result), *versions]) + " |")
        if result.get("reason"):
            reason = " ".join(result["reason"].split()).replace("<", "&lt;").replace(">", "&gt;")
            issues.setdefault(reason, []).append(key)
    if issues:
        lines.extend(["", "## Verification Limitations", ""])
        lines.extend(f"- {', '.join(ids)} — {reason}" for reason, ids in issues.items())
    lines.extend(["", "## Sources", ""])
    lines.extend(f"- [{name}]({url})" for name, url in data["sources"].items())
    return "\n".join(lines) + "\n"


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(content, encoding="utf-8", newline="\n")
    temp.replace(path)


def select(data, args):
    rows = [row for row in data["targets"]
            if all(not getattr(args, key) or row[key] == getattr(args, key) for key in ("loader", "minecraft", "id"))]
    if not rows:
        raise ValueError("No matching targets")
    if args.github:
        fields = ("id", "minecraft", "loader", "java", "loaderVersion")
        return {"include": [{k: row[k] for k in fields} for row in rows]}
    return [row["id"] for row in rows]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("refresh", help="Refresh the complete catalog from official sources")
    check = commands.add_parser("check", help="Validate the catalog offline by default")
    check.add_argument("--forge", action="store_true", help="Also check every Minecraft release against Forge Maven")
    listing = commands.add_parser("list")
    listing.add_argument("--github", action="store_true", help="GitHub Actions strategy.matrix JSON")
    listing.add_argument("--loader", choices=LOADERS)
    listing.add_argument("--minecraft")
    listing.add_argument("--id")
    profile = commands.add_parser("integrations", help="List exact optional files and recorded client checks")
    profile.add_argument("target")
    profile.add_argument("--mod", choices=integration_catalog.MODS)
    profile.add_argument("--versions", default="all", help="minimum, latest, bounds, all or an exact version")
    docs = commands.add_parser("docs")
    docs.add_argument("--reports", type=Path, help="Directory with <target>.json reports")
    docs.add_argument("--record", action="store_true", help="Keep supplied evidence in the catalog")
    docs.add_argument("--output", type=Path, default=DOCS)
    args = parser.parse_args()
    if args.command == "refresh":
        data = generate()
        if MATRIX.exists():
            preserve_results(json.loads(MATRIX.read_bytes()), data)
    else:
        data = json.loads(MATRIX.read_bytes())
    validate(data)
    if args.command == "list":
        print(json.dumps(select(data, args), separators=(",", ":")))
        return
    reports = data.get("verification", {})
    if args.command == "integrations":
        row = next((r for r in data["targets"] if r["id"] == args.target), None)
        if not row:
            parser.error("Expected a target from the catalog")
        checks = reports.get(row["id"], {}).get("integrations", {})
        result = {}
        for mod in (args.mod,) if args.mod else integration_catalog.MODS:
            history = integration_catalog.profiles(data, row, mod)
            result[mod] = [dict(f, functional=checks.get(mod, {}).get(f["version"]))
                           for f in integration_catalog.select(history, args.versions)]
        print(json.dumps(result, indent=2))
        return
    if args.command == "check" and DOCS.read_text(encoding="utf-8") != render(data, reports):
        raise ValueError("Stale docs/COMPATIBILITY.md. Run python scripts/matrix.py docs.")
    if args.command == "check" and args.forge:
        check_forge_coverage(data, source("forge"))
        print("Forge Maven coverage and pinned versions verified")
    if args.command == "docs":
        if args.record and not args.reports:
            parser.error("--record requires --reports")
        if args.reports:
            reports = read_reports(data, args.reports)
            if args.record:
                data.setdefault("verification", {}).update(reports)
                reports = data["verification"]
    if args.command in ("docs", "refresh"):
        content = render(data, reports)
        if args.command == "refresh" or args.record:
            write(MATRIX, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        write(args.output if args.command == "docs" else DOCS, content)
    print(f"{len(data['releases'])} stable releases, {len(data['targets'])} targets, {len(reports)} reports")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, ET.ParseError) as error:
        sys.exit(f"matrix: {error}")
