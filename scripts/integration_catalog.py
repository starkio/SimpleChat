"""Lock each optional mod and its independent installation profiles by content."""
import hashlib
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit
import zipfile
import vanish119

PAIR = ("luckperms", "ftbteams")
FABRIC_PROJECTS = {"placeholder": "eXts2L7r", "vanish": "UL4bJFDY"}
NEO_PLACEHOLDER = "DId6OAYY"
# Vanish 1.5.3 shipped configurate-hocon without configurate-core. The server
# fails at the Vanish entrypoint before players can join. Fixed in 1.5.4.
VANISH_MISSING_CONFIGURATE = {
    "63862306640fb3f1f1096b2a98ce6f4e59bce4af",  # 1.20.1
    "a7b77d8fee8277d8f4fb04d43c5a3c8d28bd09fe",  # 1.20.4
    "75a0cfbe2ea32a2772d64686660ad0bce9401163",  # 1.20.5-rc2
    "c187821a430c046a9c68d3cae6793a83819bcc9d",  # 1.5.10+1.21.4
    "76f4af2690e74c2a0f33ced249ed5f23a5368ecd",  # 1.5.12+1.21.5-rc1
    "109e5ea392b514134e96b69757255d26aa672958",  # 1.5.12+1.21.5
    "a9a028d7563fb4398cefa996f53d9b4904d2928b",  # 1.6.6+26.1
}
# The player visibility lookup in these 1.6.3 builds recurses on the same key.
# Drex fixed the call to use the command source in 1.6.4.
VANISH_RECURSIVE_VISIBILITY = {
    "24a58cdfc85d8768d62a83cd1b69cd88e9eaa40f",  # 1.21/1.21.1
    "fd0cf0214a2a9cf7695071e14c75d3a2df3613c3",  # 1.21.4
    "4b24326f2dfd3a1099f3e382fdc2a78755c80f0a",  # 1.21.5
    "556e592f783855308b6db15a23d9dfdb5ef7398a",  # 1.21.6–1.21.8
    "57e430c20d373f29f828b5d5bc869f698f7e93f7",  # 1.21.9
    "8c75368a553400b2f78a90630d8969233ff9f9c5",  # 1.21.10
    "d8688f12f6fba441fecabaed66d08166578db624",  # 1.21.11
}
# These builds have broken mixin targets or an invalid resource identifier.
VANISH_BROKEN_FILES = VANISH_MISSING_CONFIGURATE | VANISH_RECURSIVE_VISIBILITY | {
    "d856b282409a66f99c07194ee423db1ee9c46173",  # 1.6.12+26.1.2
    "79254b53b2317ccae14bcedbd6e6db03fcf7878a",  # 1.6.12+1.21.11, same predicate mixin
    "dbbe2ea667f26a808af03c29a90c194cdb1b64ad",  # 1.5.16+1.21.4, minecart injection
    "7eb76e2d6b021d93f298fc166254410458d53133",  # 1.5.17+1.21.4, same mixin
    "cb638de764ca1a1799116de7085654962f4d1966",  # 1.5.14+1.21.5, invalid resource id
    "16c850b15b80d65ba37a5b66681bece608d40613",  # 1.5.7+1.21.2-rc2, removed Entity method
}
VANISH_GAME_CONFLICTS = {
    # This file works on 1.21.2 and 1.21.3. The particle injection fails on 1.21.4.
    ("1.21.4", "9a549a5eebd2d5e279858940212f4de8f42f558b"),
}
# The 1.21.3 files below also passed multiplayer chat on 1.21.2. The
# tagged 1.21.2 RC build still calls the removed Entity.getCommandSource method.
VANISH_1212_COMPATIBLE = {
    "PQuYzbZ6": "9a549a5eebd2d5e279858940212f4de8f42f558b",
    "zKnrPVDF": "fb154fcd950013c06212cb395358c625c323c82a",
}
# The published 1.6.7 shadow JAR omitted these four APIs. The 1.6.8 JAR
# includes identical bytes. Keep the official dependencies of 1.6.7 explicit.
VANISH_167 = "34b24a924a26d821ce0cfbff62cd8399629b8b4a"
VANISH_167_APIS = {
    "4a50e54576479aa350a6301c74df6c2909eb2f97": dict(id="player-data-api", version="0.10.0+26.1",
        filename="player-data-api-0.10.0+26.1.jar",
        url="https://maven.nucleoid.xyz/eu/pb4/player-data-api/0.10.0+26.1/player-data-api-0.10.0+26.1.jar"),
    "8c536967c417676af59b4574fc079444a19c87fd": dict(id="fabric-permissions-api", version="0.7.0",
        filename="fabric-permissions-api-0.7.0.jar",
        url="https://repo.maven.apache.org/maven2/me/lucko/fabric-permissions-api/0.7.0/fabric-permissions-api-0.7.0.jar"),
    "2e1ba43540de785b4cfa2c770c6624174e49a737": dict(id="placeholder-api", version="3.0.0-beta.1+26.1",
        filename="placeholder-api-3.0.0-beta.1+26.1.jar",
        url="https://maven.nucleoid.xyz/eu/pb4/placeholder-api/3.0.0-beta.1+26.1/placeholder-api-3.0.0-beta.1+26.1.jar"),
    "4cbd3f29088e6fde48a1fad5706be184bcec4ec3": dict(id="server-translations-api", version="3.0.0+26.1-pre-3",
        filename="server-translations-api-3.0.0+26.1-pre-3.jar",
        url="https://maven.nucleoid.xyz/xyz/nucleoid/server-translations-api/3.0.0+26.1-pre-3/server-translations-api-3.0.0+26.1-pre-3.jar"),
}
# These published assets predate the project's Modrinth history.
PB4_RELEASES = "https://github.com/Patbox/TextPlaceholderAPI/releases/download"
PB4_LEGACY = {
    "0.1.0": "d6631112d9fc04a58689727f9fea15e07fe0c7d2",
    "0.1.1": "8249a2f2878525dac0652abd47cb7bf9928fe74d",
    "0.1.2": "44cdceb6b9144fa1f82a17733136840f0f848162",
    "0.1.3": "688a6fcca0969cabb841daed4b60ae50e4b5208d",
    "0.2.0": "15579e18eecac6d2a0334f76baa02f8c52890c61",
    "0.2.1": "72de2e66c9d8ebb0a5b4eae0084bdb8a8bcc6035",
    "0.3.0": "13336572beab8c051c8cfc94fb8ca60e80f25649",
}
MODS = PAIR + tuple(FABRIC_PROJECTS)
HOSTS = {"maven.ftb.dev", "edge.forgecdn.net", "mediafilez.forgecdn.net", "cdn.modrinth.com"}
CACHE = Path(__file__).resolve().parents[1] / "build/integration-cache"


def version_key(version):
    # Fabric metadata may include platform suffixes. FTB uses a numeric -build.N.
    match = re.match(r"^[vV]?(\d+(?:\.\d+)+)(?:-build[.-](\d+))?", version)
    if not match:
        raise ValueError(f"Bad optional mod version {version}")
    return tuple(map(int, match[1].split("."))) + ((int(match[2]),) if match[2] else ())


def order(version):
    # PB4 publishes prereleases and releases with the same numeric prefix.
    part = version.partition("+")[0]
    return version_key(version), "-" not in part, version


def legacy_asset(version):
    filename = ("fabric-" if version == "0.3.0" else "") + f"placeholder-api-{version}.jar"
    return dict(id="placeholder", version=version, filename=filename, sha1=PB4_LEGACY[version],
                url=f"{PB4_RELEASES}/{version}/{filename}", channel="release")


def vanish_conflicts(minecraft, digest):
    return digest in VANISH_BROKEN_FILES or (minecraft, digest) in VANISH_GAME_CONFLICTS


def is_legacy_asset(digest, file):
    if file["id"] != "placeholder" or file["version"] not in PB4_LEGACY:
        return False
    expected = legacy_asset(file["version"])
    return digest == expected["sha1"] and all(file[k] == expected[k] for k in ("url", "filename"))


def api_matches(archive, mod, major, named):
    """Check the public members used by the adapter, without loading third-party code."""
    from ftbteams_versions import class_info

    classes = {}

    def has(owner, name, descriptor, static=True):
        if owner not in classes:
            path = owner + ".class"
            classes[owner] = class_info(archive.read(path))[1] if path in archive.namelist() else {}
        flags = classes[owner].get((name, descriptor), 0)
        return bool(flags & 1) and bool(flags & 8) == static

    player = "Lnet/minecraft/server/level/ServerPlayer;" if named else "Lnet/minecraft/class_3222;"
    if mod == "vanish":
        api = "me/drex/vanish/api/VanishAPI"
        manager = "me/drex/vanish/config/ConfigManager"
        config = "me/drex/vanish/config/VanishConfig"
        entity = "Lnet/minecraft/world/entity/Entity;" if named else "Lnet/minecraft/class_1297;"
        # Early releases exposed INSTANCE and had no way to opt in to chat while hidden.
        legacy = has(manager, "INSTANCE", f"L{manager};") and has(manager, "vanish", f"()L{config};", False)
        current = has(manager, "vanish", f"()L{config};") and has(config, "disableChat", "Z", False)
        return ((legacy or current) and has(api, "isVanished", f"({entity})Z")
                and has(api, "canSeePlayer", f"({player}{player})Z"))

    if major == 0:
        major = 1  # 0.x and 1.x both use PlaceholderContext.create and getText.
    package = "eu/pb4/placeholders/" + ("" if major == 1 else "api/")
    # NeoForge 1.21.11 uses Mojang names with the PB4 2.x context.
    context = package + ("ServerPlaceholderContext" if major == 3 else "PlaceholderContext")
    result = package + "PlaceholderResult"
    text = "Lnet/minecraft/network/chat/Component;" if named else "Lnet/minecraft/class_2561;"
    getter = {1: "getText", 2: "text", 3: "component"}.get(major)
    if not has(result, "isValid", "()Z", False) or not has(result, getter, "()" + text, False):
        return False
    if major == 1:
        return (has(context, "create", f"(Ljava/lang/String;{player})L{context};")
                and has(package + "PlaceholderAPI", "parsePlaceholder", f"(L{context};)L{result};"))
    identifier = "Lnet/minecraft/resources/Identifier;" if named else "Lnet/minecraft/class_2960;"
    parse = "parseServerPlaceholder" if major == 3 else "parsePlaceholder"
    return (has(context, "of", f"({player})L{context};")
            and has(package + "Placeholders", parse, f"({identifier}Ljava/lang/String;L{context};)L{result};"))


def modrinth_histories(rows, catalog):
    """Resolve the actual provider, mappings and API independently for each loader."""
    import ftbteams_versions as fabric
    import luckperms_versions as modrinth

    history = {mod: {} for mod in FABRIC_PROJECTS}
    for source, project in {**FABRIC_PROJECTS, "placeholder-neoforge": NEO_PLACEHOLDER}.items():
        neo = source == "placeholder-neoforge"
        mod = "placeholder" if neo else source
        loaders = ("neoforge",) if neo else ("fabric", "quilt")
        targets = [row for row in rows if row["loader"] in loaders]
        if not catalog[source]:
            raise ValueError(f"Empty release list for {project}")
        candidates = []
        if source == "placeholder":
            legacy = [r for r in targets if r["minecraft"] == "1.16.5"]
            if legacy:
                candidates.extend((legacy_asset(version), legacy) for version in PB4_LEGACY)
        for record in catalog[source]:
            if record["project_id"] != project or record["status"] != "listed":
                continue
            if mod == "vanish" and record["id"] == "271PpWEn":
                original = modrinth.artifact(record)
                if original["sha1"] != vanish119.SOURCE_SHA1 or original["url"] != vanish119.SOURCE_URL:
                    raise ValueError("The published Vanish input changed")
                for row in (r for r in targets if r["minecraft"] == "1.19"):
                    api = fabric.server_api("1.19", row["loader"], row["loaderVersion"], row["java"])
                    if not api or api["sha1"] != vanish119.FABRIC_API_SHA1:
                        raise ValueError("The verified Fabric API for the Vanish 1.19 backport changed")
                    history[mod].setdefault(row["id"], []).append({
                        "id": "vanish", "channel": "backport", "version": vanish119.VERSION,
                        "filename": vanish119.FILENAME, "sha1": vanish119.SHA1, "url": vanish119.SOURCE_URL,
                        "dependencies": [api],
                    })
            # Quilt can load Fabric PB4 even when Modrinth omits the Quilt tag.
            verified_vanish = VANISH_1212_COMPATIBLE.get(record["id"]) if mod == "vanish" else None
            matches = [r for r in targets if (r["minecraft"] in record["game_versions"]
                                             or verified_vanish and r["minecraft"] == "1.21.2")
                       and (r["loader"] in record["loaders"] or
                            mod == "placeholder" and r["loader"] == "quilt" and "fabric" in record["loaders"])]
            if matches:
                file = dict(id=mod, channel=record["version_type"], **modrinth.artifact(record))
                if verified_vanish and file["sha1"] != verified_vanish:
                    raise ValueError(f"Vanish file changed since verification: {file['filename']}")
                if mod == "vanish" and file["sha1"] in VANISH_BROKEN_FILES:
                    continue
                candidates.append((file, matches))
        with ThreadPoolExecutor(max_workers=5) as pool:
            paths = pool.map(modrinth.checked_jar, (f for f, _ in candidates))
            for (file, matches), path in zip(candidates, paths):
                identifier, version, required, platform, java, _ = fabric.inspect(file)
                expected = ("vanish", "melius-vanish") if mod == "vanish" else ("placeholder-api",)
                if neo:
                    expected = ("placeholder_api_neoforge",)
                # The build suffix in a descriptor may also include the Minecraft prerelease.
                if (identifier not in expected or platform != ("neoforge" if neo else "fabric")
                        or version.split("+")[0] != file["version"].split("+")[0]):
                    raise ValueError(f"Unexpected descriptor for {file['filename']}")
                with zipfile.ZipFile(path) as archive:
                    if not api_matches(archive, mod, version_key(version)[0],
                                       neo or matches[0]["mappings"] == "unobfuscated"):
                        continue
                for row in matches:
                    if mod == "vanish" and vanish_conflicts(row["minecraft"], file["sha1"]):
                        continue
                    if neo:
                        if (required.keys() - {"minecraft", "neoforge", "java"}
                                or not fabric.compatible(row, dict(file, id=identifier))):
                            continue
                    elif java > row["java"] or not modrinth.supports(row, required):
                        continue
                    if mod == "placeholder" and version_key(version)[0] != placeholder_major(row):
                        continue
                    dependencies = []
                    if any(key == "fabric" or key.startswith("fabric-") for key in required):
                        api = fabric.server_api(row["minecraft"], row["loader"], row["loaderVersion"], row["java"])
                        if not api:
                            continue
                        dependencies.append(api)
                    if mod == "vanish" and file["sha1"] == VANISH_167:
                        dependencies.extend(dict(api, sha1=sha1) for sha1, api in VANISH_167_APIS.items())
                    history[mod].setdefault(row["id"], []).append(dict(file, dependencies=dependencies))
    return history


def placeholder_major(row):
    game = version_key(row["minecraft"])
    if game == (1, 16, 5):
        return 0
    return 1 if game < (1, 19) else 3 if game >= (26, 1) else 2


def apply(data, histories):
    files = {}

    def pin(file):
        digest = file["sha1"]
        item = {k: file[k] for k in ("id", "version", "url", "filename")}
        previous = files.setdefault(digest, item)
        if (previous["id"], previous["version"]) != (item["id"], item["version"]):
            raise ValueError(f"Different mods claim the same digest: {previous!r}, {item!r}")
        return digest

    for row in data["targets"]:
        row["profiles"] = {}
        for mod in MODS:
            if mod not in histories:
                continue
            candidates = sorted(histories[mod].get(row["id"], []), key=lambda x: order(x["version"]))
            if mod == "luckperms":
                # CurseForge and Modrinth label identical bytes differently (5.x.y / v5.x.y-fabric).
                candidates = [dict(f, version=".".join(map(str, version_key(f["version"])))) for f in candidates]
            row["integrations"][mod] = candidates[0]["version"] if candidates else None
            if candidates:
                row["profiles"][mod] = [
                    {"jar": pin(file), "channel": file["channel"],
                     **({"client": file["client"]} if "client" in file else {}),
                     "dependencies": [pin(d) for d in file.get("dependencies", [])]}
                    for file in candidates]
    data["integrationFiles"] = dict(sorted(files.items()))
    validate(data)


def profiles(data, row, mod):
    files = data["integrationFiles"]
    return [dict(files[p["jar"]], sha1=p["jar"], channel=p["channel"],
                 client=p.get("client", "vanilla"),
                 dependencies=[dict(files[key], sha1=key) for key in p["dependencies"]])
            for p in row["profiles"].get(mod, [])]


def validate_file(digest, file):
    url = urlsplit(file["url"])
    official_api = VANISH_167_APIS.get(digest)
    pinned_api = official_api and all(file[k] == value for k, value in official_api.items())
    if (not re.fullmatch("[0-9a-f]{40}", digest) or url.scheme != "https"
            or url.netloc not in HOSTS and not pinned_api and not is_legacy_asset(digest, file)
            or not url.path.endswith(".jar") or url.query or url.fragment or ".." in url.path.split("/")
            or not re.fullmatch(r"[\w+-][\w.+-]*\.jar", file["filename"])
            or not re.fullmatch(r"[\w.+-]+", file["version"])
            or not re.fullmatch(r"[\w-]+", file["id"])):
        raise ValueError(f"Invalid integration artifact: {file!r}")


def validate(data):
    files = data["integrationFiles"]
    for digest, item in files.items():
        validate_file(digest, item)
    referenced = set()
    for row in data["targets"]:
        if not set(row["profiles"]) <= set(MODS):
            raise ValueError(f"Unknown integration in {row['id']}")
        # Older two-mod catalogs only stored an informational PB4 version.
        for mod in MODS if "vanish" in row["integrations"] else PAIR:
            history = profiles(data, row, mod)
            versions = [item["version"] for item in history]
            if (versions != sorted(set(versions), key=order)
                    or row["integrations"][mod] != (versions[0] if versions else None)):
                raise ValueError(f"Invalid minimum or history: {row['id']} {mod}")
            for file in history:
                jars = [file, *file["dependencies"]]
                channels = ("release", "alpha", "beta")
                if mod in FABRIC_PROJECTS:
                    neo = row["loader"] == "neoforge" and mod == "placeholder"
                    project = NEO_PLACEHOLDER if neo else FABRIC_PROJECTS[mod]
                    prefix = f"https://cdn.modrinth.com/data/{project}/versions/"
                    trusted = file["url"].startswith(prefix) or is_legacy_asset(file["sha1"], file)
                    if ((not neo and row["loader"] not in ("fabric", "quilt")) or not trusted
                            or neo and (file["dependencies"] or version_key(row["minecraft"]) < (1, 21, 11))
                            or mod == "placeholder" and version_key(file["version"])[0] != placeholder_major(row)
                            or mod == "vanish" and (vanish_conflicts(row["minecraft"], file["sha1"])
                                                   or not any(d["id"] == "fabric-api" for d in file["dependencies"]))):
                        raise ValueError(f"Incompatible integration: {row['id']} {mod}")
                if mod == "ftbteams" and file["url"].startswith("https://maven.ftb.dev/releases/dev/ftb/mods/"):
                    channels += ("maven",)
                if file["sha1"] == vanish119.SHA1:
                    if (mod != "vanish" or row["minecraft"] != "1.19" or file["channel"] != "backport"
                            or file["version"] != vanish119.VERSION or file["filename"] != vanish119.FILENAME
                            or file["url"] != vanish119.SOURCE_URL
                            or [(d["id"], d["sha1"]) for d in file["dependencies"]]
                               != [("fabric-api", vanish119.FABRIC_API_SHA1)]):
                        raise ValueError(f"Incorrect Vanish 1.19 backport for {row['id']}")
                    channels += ("backport",)
                supplemental = {j["sha1"] for j in file["dependencies"]} & VANISH_167_APIS.keys()
                if supplemental != (VANISH_167_APIS.keys() if file["sha1"] == VANISH_167 else set()):
                    raise ValueError(f"Incorrect Vanish dependencies for {row['id']} {mod}")
                if (file["id"] != mod or file["channel"] not in channels
                        or len({j["id"] for j in jars}) != len(jars)
                        or len({j["filename"].lower() for j in jars}) != len(jars)
                        or any(j["id"] in MODS for j in file["dependencies"])):
                    raise ValueError(f"Invalid dependencies for {row['id']} {mod}")
                if file["client"] == "fabric-registry-sync":
                    valid = (row.get("loader") in ("fabric", "quilt") and mod == "ftbteams"
                             and any(d["id"] == "fabric-api" for d in file["dependencies"]))
                elif file["client"] == "forge-luckperms":
                    valid = row.get("loader") == "forge" and mod == "luckperms"
                elif file["client"] == "neoforge-ftbteams":
                    valid = row.get("loader") == "neoforge" and mod == "ftbteams"
                else:
                    valid = file["client"] == "vanilla"
                if not valid:
                    raise ValueError(f"Unknown client requirements for {row['id']} {mod}")
                referenced.update(j["sha1"] for j in jars)
    if referenced != files.keys():
        raise ValueError("Unreferenced integration artifacts")


def install(file, directory, download):
    digest = file["sha1"]
    validate_file(digest, file)
    cache = CACHE / digest / file["filename"]
    raw = cache.read_bytes() if cache.is_file() else None
    if raw is None or hashlib.sha1(raw).hexdigest() != digest:
        raw = vanish119.build(download) if digest == vanish119.SHA1 else download(file["url"])
        if hashlib.sha1(raw).hexdigest() != digest:
            raise ValueError(f"Checksum mismatch: {file['filename']}")
        cache.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=cache.parent, delete=False) as tmp:
            tmp.write(raw)
        staged = Path(tmp.name)
        try:
            staged.replace(cache)
        except PermissionError:
            if not cache.is_file() or hashlib.sha1(cache.read_bytes()).hexdigest() != digest:
                raise
        finally:
            staged.unlink(missing_ok=True)
    with (directory / file["filename"]).open("xb") as out:
        out.write(raw)


def select(records, versions):
    if versions == "all" or not records:
        return records
    if versions == "bounds":
        return records[:1] + (records[-1:] if len(records) > 1 else [])
    if versions == "minimum":
        return records[:1]
    if versions == "latest":
        return records[-1:]
    return [f for f in records if f["version"] == versions]


def identity(row, file, sha256):
    return {"id": row["id"], "sha256": sha256, "mod": file["id"], "version": file["version"],
            **({"client": file["client"]} if file.get("client", "vanilla") != "vanilla" else {}),
            "modSha1": file["sha1"], "dependencies": [d["sha1"] for d in file["dependencies"]]}


def report_name(row, file, companion=None):
    suffix = "--with-" + companion["sha1"] if companion else ""
    return f"{row['id']}--{file['id']}--{file['sha1']}{suffix}"


def read_result(row, report, directory, file, companion=None):
    if not report.get("build") or not report.get("sha256"):
        return None
    path = directory / (report_name(row, file, companion) + ".json")
    if not path.is_file():
        return None
    raw = json.loads(path.read_bytes())
    wanted = identity(row, file, report["sha256"])
    also = identity(row, companion, report["sha256"]) if companion else None
    if (raw.get("also") != also or raw.get("client", "vanilla") != file["client"]
            or any(raw.get(k) != v for k, v in wanted.items())):
        return None  # The JAR, mod pair, dependencies or client changed.
    return all(raw.get(k) is True for k in ("startup", "commands", "functional", "shutdown"))


def minimum_pair(data, row, report, directory):
    if not all(row["profiles"].get(mod) for mod in PAIR):
        return None
    first, second = (profiles(data, row, mod)[0] for mod in PAIR)
    return read_result(row, report, directory, first, second)


def results(data, row, report, directory):
    checked = {}
    if not report.get("build") or not report.get("sha256"):
        return checked
    for mod in MODS:
        for file in profiles(data, row, mod):
            success = read_result(row, report, directory, file)
            if success is not None:
                checked.setdefault(mod, {})[file["version"]] = success
    return checked


def describe(data, row, result, mod):
    history = profiles(data, row, mod)
    if not history:
        return "—"
    checks = result.get("integrations", {}).get(mod, {})

    def label(file):
        mark = {True: "✓", False: "✗", None: "·"}[checks.get(file["version"])]
        channel = " " + file["channel"] if file["channel"] != "release" else ""
        client = {"fabric-registry-sync": " †", "forge-luckperms": " ‡",
                  "neoforge-ftbteams": " §", "vanilla": ""}[file["client"]]
        return mark + " " + file["version"] + channel + client

    bounds = " … ".join(label(f) for f in select(history, "bounds"))
    passed = sum(value is True for value in checks.values())
    failed = [f["version"] for f in history[1:-1] if checks.get(f["version"]) is False]
    details = f"{passed}/{len(history)}"
    if failed:
        details += ", ✗ " + ", ".join(failed)
    return f"{bounds} ({details})"
