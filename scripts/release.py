"""Validate an exact release set and prepare identical upload payloads offline and in CI."""
from __future__ import annotations

import argparse
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import secrets
import subprocess
import sys
import urllib.request

import integration_catalog

MATRIX = Path("versions/matrix.json")
REPORTS = Path("build/reports/compatibility")
DIST = Path("dist")
OUTPUT = Path("build/release")
COPY_PREVIEW = Path("build/release-preview")
MODRINTH_DEPENDENCIES = Path("versions/modrinth-dependencies.json")
MODRINTH = "O2DN3m2D"
GITHUB_REPOSITORY = "https://github.com/starkio/SimpleChat"
DRAFT_COPY = "<!-- release-copy: draft -->"
GITHUB_ONLY = "<!-- github-only -->"
LOADERS = {"fabric": "Fabric", "forge": "Forge", "neoforge": "NeoForge", "quilt": "Quilt"}
INTEGRATIONS = {
    "luckperms": "LuckPerms",
    "ftbteams": "FTB Teams",
    "placeholder": "Placeholder API",
    "vanish": "Vanish",
}


def version():
    props = Path("gradle.properties").read_text(encoding="utf-8")
    found = re.findall(r"^mod_version\s*=\s*(\d+\.\d+\.\d+(?:-[\w.-]+)?)\s*$", props, re.M)
    if len(found) != 1:
        raise ValueError("Expected one explicit mod_version in gradle.properties")
    return found[0]


def targets(matrix=None):
    if matrix is None:
        matrix = json.loads(MATRIX.read_bytes())
    result = {}
    for row in matrix["targets"]:
        key = row["id"]
        if (row["loader"] not in LOADERS or not re.fullmatch(r"\d+(?:\.\d+){1,2}", row["minecraft"])
                or key != row["minecraft"] + "-" + row["loader"] or key in result):
            raise ValueError(f"Invalid or duplicate target {key!r}")
        result[key] = row
    if not result:
        raise ValueError("Empty target matrix")
    return result


def minecraft_versions(values):
    if (not isinstance(values, list) or not values
            or any(not isinstance(game, str) or not re.fullmatch(r"\d+(?:\.\d+){1,2}", game)
                   for game in values)
            or len(values) != len(set(values))):
        raise ValueError("Expected distinct Minecraft versions, e.g. 26.1,1.21.6")
    return tuple(values)


def parse_minecraft_option(text):
    return minecraft_versions([game.strip() for game in text.split(",")])


def minecraft_targets(rows, games):
    selected = {key: row for key, row in rows.items() if row["minecraft"] in games}
    missing = set(games) - {row["minecraft"] for row in selected.values()}
    if missing:
        raise ValueError("No supported targets for Minecraft " + ", ".join(sorted(missing)))
    return selected


def configured_scope(mod_version):
    path = Path("docs/releases") / f"{mod_version}.json"
    if not path.is_file():
        return ()
    data = json.loads(path.read_bytes())
    if not isinstance(data, dict) or set(data) != {"minecraft"}:
        raise ValueError(f"{path}: expected a minecraft list")
    return minecraft_versions(data["minecraft"])


def tag_scope(tag, mod_version):
    base = f"v{mod_version}"
    if tag == base:
        return configured_scope(mod_version)
    match = re.fullmatch(re.escape(base) + r"\+mc(\d+(?:\.\d+){1,2})", tag or "")
    if not match:
        raise ValueError(f"Expected tag {base} or {base}+mc<Minecraft version>, got {tag!r}")
    return (match[1],)


def jar_for(key, mod_version):
    return DIST / f"simplechat-{mod_version}-mc{key}.jar"


@lru_cache(maxsize=1)
def artifact():
    return runpy.run_path(str(Path(__file__).resolve().parents[1] / "build-logic/artifact.py"))


def artifact_validator():
    return artifact()["verify"]


def release_name(mod_version):
    return f"{artifact()['MOD_NAME']} ({mod_version})"


def integration_mode(row):
    mode = os.getenv("INTEGRATION_VERSIONS") or "bounds"
    if mode not in ("bounds", "all"):
        raise ValueError("Expected INTEGRATION_VERSIONS=bounds or all")
    # Some broken builds (in particular 5.5.0) are between two good releases.
    # Exercise every pinned profile on targets with version-specific LP hooks.
    game = integration_catalog.version_key(row["minecraft"])
    if (game == (1, 21, 5)
            or row["loader"] == "forge" and game == (1, 19)
            or row["loader"] == "neoforge" and row["minecraft"] in (
                "1.20.5", "1.20.6", "1.21.10", "26.1", "26.1.1", "26.1.2")
            or row["loader"] in ("fabric", "quilt") and (1, 19, 1) <= game <= (1, 19, 3)
            or row["loader"] in ("forge", "neoforge") and (1, 21) <= game < (1, 21, 5)):
        return "all"
    return mode


def require_integrations(data, row, results):
    mode = integration_mode(row)
    for mod in row.get("profiles", {}):
        required = integration_catalog.select(integration_catalog.profiles(data, row, mod), mode)
        if any(results.get(mod, {}).get(f["version"]) is not True for f in required):
            raise ValueError(f"{row['id']}: missing successful {mod} chat checks")


def matching_build_report(key, digest):
    path = REPORTS / (key + ".json")
    if not path.is_file():
        return None
    report = json.loads(path.read_bytes())
    if (report.get("id") != key or report.get("build") is not True
            or report.get("sha256", "").lower() != digest):
        return None
    return report


def validate(row, mod_version):
    key = row["id"]
    path = jar_for(key, mod_version)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    report = matching_build_report(key, digest)
    if report is None:
        raise ValueError(f"{key}: missing successful build or SHA-256 mismatch")
    for test in ("startup", "functional"):
        if test in report and report[test] is not True:
            raise ValueError(f"{key}: failed {test}")
    if os.getenv("MINECRAFT_EULA") == "true" and not (
            report.get("startup") is True and report.get("functional") is True):
        raise ValueError(f"{key}: missing requested server or chat result")
    artifact_validator()(row, path)
    checks = {k: report[k] for k in ("build", "startup", "functional") if k in report}
    if row.get("profiles"):
        data = json.loads(MATRIX.read_bytes())
        results = integration_catalog.results(data, row, report, REPORTS.parent / "integrations")
        if results:
            checks["integrations"] = results
            if any(False in versions.values() for versions in results.values()):
                raise ValueError(f"{key}: failed optional integration test")
        if os.getenv("MINECRAFT_EULA") == "true":
            require_integrations(data, row, results)
    return digest, checks


def notes_file(mod_version, tag):
    add_support = tag is not None and tag != f"v{mod_version}"
    notes_key = tag[1:] if add_support else mod_version
    return Path("docs/releases") / f"{notes_key}.md"


def changelog(mod_version, games=(), tag=None):
    heading = f"# {release_name(mod_version)}\n\n"
    notes = notes_file(mod_version, tag)
    highlights = notes.read_text(encoding="utf-8").removeprefix(DRAFT_COPY).strip() if notes.is_file() else ""
    if games:
        heading += f"**Minecraft:** {', '.join(games)}\n\n"
    if highlights:
        return f"{heading}{highlights}\n"
    if tag is not None and tag != f"v{mod_version}":
        return f"{heading}Added support for Minecraft {games[0]}.\n"
    return heading


def download_table(files, tag):
    by_game = {}
    for item in files:
        filename = Path(item["path"]).name
        game, loader = item["id"].split("-", 1)
        url = f"{GITHUB_REPOSITORY}/releases/download/{tag}/{filename}"
        by_game.setdefault(game, {})[loader] = f"[JAR]({url})"
    lines = ["## Downloads", "", "| Minecraft | " + " | ".join(LOADERS.values()) + " |",
             "| --- | " + " | ".join("---" for _ in LOADERS) + " |"]
    for game in sorted(by_game, key=integration_catalog.version_key, reverse=True):
        links = (by_game[game].get(loader, "—") for loader in LOADERS)
        lines.append(f"| {game} | " + " | ".join(links) + " |")
    return "\n".join(lines)


def refresh_modrinth_dependencies():
    from matrix import source

    data = json.loads(MATRIX.read_bytes())
    wanted = {file["sha1"] for row in targets(data).values() for mod in INTEGRATIONS
              for file in integration_catalog.profiles(data, row, mod)
              if file["channel"] != "backport"}
    records = {}
    for provider in ("luckperms", "placeholder", "placeholder-neoforge", "vanish"):
        for version in sorted(source(provider), key=lambda item: item["date_published"], reverse=True):
            if version["status"] != "listed" or version["version_type"] != "release":
                continue
            files = version["files"]
            primary = next((file for file in files if file["primary"]), files[0] if len(files) == 1 else None)
            if primary and primary["filename"].endswith(".jar"):
                digest = primary["hashes"]["sha1"]
                if digest in wanted:
                    records.setdefault(digest, {
                        "project": version["project_id"], "version": version["id"],
                        "game_versions": sorted(version["game_versions"]), "loaders": sorted(version["loaders"]),
                    })
    lines = [f"  {json.dumps(digest)}: {json.dumps(records[digest])}" for digest in sorted(records)]
    MODRINTH_DEPENDENCIES.write_text("{\n" + ",\n".join(lines) + "\n}\n", encoding="utf-8")
    print(f"Recorded {len(records)} integration files from Modrinth")


def optional_integrations(data, listed, row, report=None):
    entries, dependencies = [], []
    reports = REPORTS.parent / "integrations"
    for mod, label in INTEGRATIONS.items():
        profiles = integration_catalog.profiles(data, row, mod)
        if not profiles:
            continue
        if mod == "placeholder" and row["loader"] == "neoforge":
            label = "Placeholder API NeoForge"
        for profile in reversed(profiles) if report is not None else ():
            native = listed.get(profile["sha1"])
            if (profile["channel"] != "release" or native is None
                    or row["minecraft"] not in native["game_versions"] or row["loader"] not in native["loaders"]
                    or integration_catalog.read_result(row, report, reports, profile) is not True):
                continue
            project, release_id = native["project"], native["version"]
            dependencies.append({"project_id": project, "version_id": release_id, "dependency_type": "optional"})
            entries.append(f"- [{label} {profile['version']}](https://modrinth.com/project/{project}/version/{release_id})")
            break
        else:
            minimum = profiles[0]
            if minimum["channel"] == "backport":
                entries.append(f"- {label} `{minimum['version']}` (1.19 backport)")
            else:
                entries.append(f"- [{label} {minimum['version']}]({minimum['url']}) (minimum supported)")
    return entries, dependencies


def metadata(data, listed, row, mod_version, tag, notes, report=None):
    name = f"{release_name(mod_version)} • {row['minecraft']} {LOADERS[row['loader']]}"
    kind = "alpha" if "-alpha" in mod_version else "beta" if "-" in mod_version else "release"
    optional, dependencies = optional_integrations(data, listed, row, report)
    shared = notes.partition("\n\n")[2] if notes.startswith("# ") else notes
    sections = [shared.partition(GITHUB_ONLY)[0].strip()]
    if row.get("loaderLibrariesFrom"):
        sections.append(f"Tested on Minecraft {row['minecraft']} with Quilt Loader {row['loaderVersion']}. "
                        f"Only the loader libraries came from the {row['loaderLibrariesFrom']} profile.")
    links = [f"[Release notes]({GITHUB_REPOSITORY}/releases/tag/{tag})"]
    if optional:
        sections.append("### Optional mods\n\n" + "\n".join(optional))
        links.append(f"[Integration guide]({GITHUB_REPOSITORY}/blob/{tag}/docs/INTEGRATIONS.md)")
    sections.append(" · ".join(links))
    description = "\n\n".join(filter(None, sections)) + "\n"
    return {
        "modrinth": {
            "name": f"{mod_version} for Minecraft {row['minecraft']} ({LOADERS[row['loader']]})",
            "version_number": mod_version, "version_type": kind,
            "project_id": MODRINTH, "game_versions": [row["minecraft"]], "loaders": [row["loader"]],
            "changelog": description, "dependencies": dependencies, "file_parts": ["file"], "primary_file": "file",
            "featured": False,
        },
        "curseforge": {
            "displayName": name, "releaseType": kind, "changelog": notes.replace(GITHUB_ONLY, ""),
            "changelogType": "markdown",
            "gameVersionNames": [row["minecraft"], LOADERS[row["loader"]], "Client", "Server"],
        },
    }


def render_copy(output, files, notes, tag):
    output.mkdir(parents=True, exist_ok=True)
    public_notes = notes.replace(GITHUB_ONLY + "\n\n", "").rstrip()
    (output / "CHANGELOG.md").write_text(f"{public_notes}\n\n{download_table(files, tag)}\n", encoding="utf-8")
    previews = output / "modrinth"
    previews.mkdir(exist_ok=True)
    pages = []
    for item in files:
        payload = item["uploads"]["modrinth"]
        name = f"{item['id']}.md"
        (previews / name).write_text(f"# {payload['name']}\n\n{payload['changelog']}", encoding="utf-8")
        pages.append(f"- [{payload['name']}]({name})")
    (previews / "index.md").write_text("# Modrinth version descriptions\n\n" + "\n".join(pages) + "\n",
                                      encoding="utf-8")


def modrinth_dependency_catalog():
    return json.loads(MODRINTH_DEPENDENCIES.read_bytes()) if MODRINTH_DEPENDENCIES.is_file() else {}


def preview_copy(tag):
    mod_version = version()
    tag = tag or f"v{mod_version}"
    games = tag_scope(tag, mod_version)
    data = json.loads(MATRIX.read_bytes())
    matrix = targets(data)
    if games:
        matrix = minecraft_targets(matrix, games)
    listed = modrinth_dependency_catalog()
    notes = changelog(mod_version, games, tag)
    files = []
    for key, row in matrix.items():
        path = jar_for(key, mod_version)
        report = matching_build_report(key, hashlib.sha256(path.read_bytes()).hexdigest()) if path.is_file() else None
        files.append({"id": key, "path": path.as_posix(),
                      "uploads": metadata(data, listed, row, mod_version, tag, notes, report)})
    render_copy(COPY_PREVIEW, files, notes, tag)
    print(f"Rendered English copy for {len(files)} targets in {COPY_PREVIEW}")


def multipart(field, payload, path):
    boundary = secrets.token_hex(24)
    prefix = (
        f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"\r\n'
        f'Content-Type: application/json\r\n\r\n{json.dumps(payload)}\r\n'
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{path.name}"\r\n'
        'Content-Type: application/java-archive\r\n\r\n'
    ).encode()
    body = prefix + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    return body, f"multipart/form-data; boundary={boundary}"


def prepare(keys=None, tag=None, *, minecraft=None):
    mod_version = version()
    games = parse_minecraft_option(minecraft) if minecraft is not None else ()
    if tag is not None:
        scope = tag_scope(tag, mod_version)
        if games and games != scope:
            raise ValueError("Minecraft selection does not match the release tag")
        games = scope
    if games and keys:
        raise ValueError("A Minecraft release must include every supported loader for the game")
    project = "" if games else os.getenv("PUB_CURSEFORGE_PROJECT_ID", "")
    if project and not re.fullmatch("[1-9][0-9]*", project):
        raise ValueError("Invalid CurseForge project ID")
    catalog = json.loads(MATRIX.read_bytes())
    listed = modrinth_dependency_catalog()
    matrix = targets(catalog)
    if games:
        matrix = minecraft_targets(matrix, games)
    if not keys and not games:
        expected = {jar_for(key, mod_version) for key in matrix}
        extra = set(DIST.rglob("*.jar")) - expected
        if extra:
            raise ValueError("Unexpected JARs in dist/: " + ", ".join(map(str, sorted(extra))))
        incomplete = [key for key in matrix if not jar_for(key, mod_version).is_file()
                      or not (REPORTS / (key + ".json")).is_file()]
        if incomplete:
            preview = ", ".join(incomplete[:12]) + (" ..." if len(incomplete) > 12 else "")
            raise ValueError(f"Missing release JAR or build report for {len(incomplete)}/{len(matrix)} targets: {preview}")
    release_tag = tag or f"v{mod_version}"
    notes = changelog(mod_version, games, tag)
    source_notes = notes_file(mod_version, tag)
    draft = source_notes.is_file() and source_notes.read_text(encoding="utf-8").startswith(DRAFT_COPY)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    data = []
    for key in keys or matrix:
        if key not in matrix:
            raise ValueError(f"Unknown target {key}")
        path = jar_for(key, mod_version)
        digest, checks = validate(matrix[key], mod_version)
        payloads = metadata(catalog, listed, matrix[key], mod_version, release_tag, notes, dict(checks, sha256=digest))
        if not project:
            del payloads["curseforge"]
        for platform, payload in payloads.items():
            multipart("data" if platform == "modrinth" else "metadata", payload, path)
        data.append({"id": key, "path": path.as_posix(), "sha256": digest, "checks": checks, "uploads": payloads})
    render_copy(OUTPUT, data, notes, release_tag)
    (OUTPUT / "SHA256SUMS").write_text("".join(f"{r['sha256']}  {Path(r['path']).name}\n" for r in data),
                                       encoding="utf-8")
    plan = {"tag": release_tag, "minecraft": list(games), "copyDraft": draft, "curseforgeProject": project, "files": data}
    missing = missing_chat_checks(plan)
    if missing:
        print("Production requires successful server and chat reports for " + ", ".join(missing))
    (OUTPUT / "plan.json").write_text(json.dumps(plan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Validated {len(data)} file(s) for {plan['tag']}. Plan in {OUTPUT}/plan.json")
    return plan


def missing_chat_checks(plan):
    return sorted(r["id"] for r in plan["files"]
                  if r["checks"].get("functional") is not True or r["checks"].get("startup") is not True)


def upload(url, auth, field, payload, path):
    body, mime = multipart(field, payload, path)
    request = urllib.request.Request(url, data=body, headers={
        **auth, "Content-Type": mime, "User-Agent": "starkio/SimpleChat (github.com/starkio/SimpleChat)"
    })
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.load(response)["id"]


def publish(plan):
    if (os.getenv("GITHUB_ACTIONS") != "true" or os.getenv("GITHUB_EVENT_NAME") != "push"
            or os.getenv("GITHUB_REF") != "refs/tags/" + plan["tag"]
            or os.getenv("PUB_MODS_ENABLE") != "true"):
        raise ValueError("Uploads require an enabled GitHub tag push")
    if plan.get("copyDraft"):
        raise ValueError("Release copy awaits owner approval")
    missing = missing_chat_checks(plan)
    if missing:
        raise ValueError("Missing successful server and chat checks: " + ", ".join(missing))
    # A publish job can have a different environment from the jobs that ran
    # the servers. Always require their evidence before creating the draft.
    data = json.loads(MATRIX.read_bytes())
    rows = targets(data)
    tag = plan["tag"]
    mod_version = version()
    games = tag_scope(tag, mod_version)
    if games:
        rows = minecraft_targets(rows, games)
        ids = sorted(item["id"] for item in plan["files"])
        if ids != sorted(rows) or plan["curseforgeProject"]:
            raise ValueError("Scoped publication requires exactly the game's targets on GitHub and Modrinth")
    for item in plan["files"]:
        require_integrations(data, rows[item["id"]], item["checks"].get("integrations", {}))
    required = ["GH_TOKEN", "PUB_MODRINTH_TOKEN"]
    if plan["curseforgeProject"]:
        required.append("PUB_CURSEFORGE_TOKEN")
    for key in required:
        if not os.getenv(key):
            raise ValueError(f"Missing {key}")
    # Leave a draft on partial failure. Never overwrite a previous release or delete tags.
    title = release_name(mod_version)
    if games:
        title += f" for Minecraft {', '.join(games)}"
    command = ["gh", "release", "create", tag, "--draft", "--verify-tag", "--title", title,
               "--notes-file", str(OUTPUT / "CHANGELOG.md")]
    if games:
        command.append("--latest=false")
    if "-" in tag:
        command.append("--prerelease")
    subprocess.run(command + [str(OUTPUT / "SHA256SUMS")] + [r["path"] for r in plan["files"]], check=True)
    for row in plan["files"]:
        path = Path(row["path"])
        ident = upload("https://api.modrinth.com/v2/version",
                       {"Authorization": os.environ["PUB_MODRINTH_TOKEN"]},
                       "data", row["uploads"]["modrinth"], path)
        print(f"{row['id']} Modrinth {ident}", flush=True)
        if plan["curseforgeProject"]:
            url = f"https://minecraft.curseforge.com/api/projects/{plan['curseforgeProject']}/upload-file"
            ident = upload(url, {"X-Api-Token": os.environ["PUB_CURSEFORGE_TOKEN"]},
                           "metadata", row["uploads"]["curseforge"], path)
            print(f"{row['id']} CurseForge {ident}", flush=True)
    command = ["gh", "release", "edit", tag, "--draft=false"]
    if games:
        command.append("--latest=false")
    subprocess.run(command, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("dry-run", "publish", "check-tag", "current-tag", "preview-copy",
                                           "refresh-modrinth-dependencies"))
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--target", action="append")
    selection.add_argument("--minecraft")
    parser.add_argument("--tag")
    args = parser.parse_args()
    if args.action == "preview-copy":
        if args.target or args.minecraft is not None:
            parser.error("preview-copy derives the release selection from the tag")
        preview_copy(args.tag)
        return
    if args.action == "refresh-modrinth-dependencies":
        if args.target or args.minecraft is not None or args.tag is not None:
            parser.error("refresh-modrinth-dependencies reads the complete matrix")
        refresh_modrinth_dependencies()
        return
    if args.action in ("check-tag", "current-tag"):
        if args.target or args.minecraft is not None:
            parser.error("check-tag derives the release selection from the tag")
        mod_version = version()
        tag = f"v{mod_version}" if args.action == "current-tag" else args.tag
        games = tag_scope(tag, mod_version)
        if games:
            minecraft_targets(targets(), games)
        print(tag if args.action == "current-tag" else ",".join(games))
        return
    if args.action == "publish" and (not args.tag or args.target or args.minecraft is not None):
        parser.error("publication requires a tag that defines the release selection")
    plan = prepare(args.target, args.tag, minecraft=args.minecraft)
    if args.action == "publish":
        publish(plan)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"release: {error}")
