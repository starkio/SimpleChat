"""Resolve published FTB Teams files and their dedicated-server dependencies.

FTB Maven also contains builds without CurseForge tags. Supplement the published
tags only with server-tested pairs. Never infer support from a numeric prefix.
"""

import hashlib
import io
import json
import re
import struct
import xml.etree.ElementTree as ET
import zipfile
from concurrent.futures import ThreadPoolExecutor
from functools import cache, lru_cache
from pathlib import Path
from tempfile import NamedTemporaryFile

import matrix
import luckperms_versions as modrinth


MAVEN = "https://maven.ftb.dev/releases/dev/ftb/mods"
PROJECTS = {"ftb-teams": (438497, 404468), "ftb-library": (438495, 404465)}
ARCHITECTURY = "lhGA9TYQ"
CACHE = matrix.ROOT / "build/integration-cache"
OUTPUT = matrix.ROOT / "build/ftbteams-versions.json"

# Exact supplementary profiles checked on dedicated servers. The Forge build
# labelled 1903 requires 1.19.4. Fabric build 2000.109 still requires ~1.19.
TEAMS_1194 = ("1903.3.1-build.102", "1904.3.2-build.103", "1904.3.2-build.108")
TEAMS_262 = ("26.1.2.1", "26.1.2.2", "26.1.2.3", "26.1.2.4", "26.1.2.5")
FTB_TEAMS_1202 = "fcfc1afb1aef5a7878f56a09868b9b6a74bf841b"
FTB_LIBRARY_1202 = "508fce27ebd021784b67402ef8fa12a1e1bd238b"
FTB_TEAMS_2004 = "4124d84889d9f849645435db3fa6d5a4d0b71a60"
FTB_LIBRARY_2004 = "0b301f49a540f6104c1fd3517d9028d961c0bf09"
FTB_TEAMS_1212 = "bd726c1139e28e629889c5614bb78d3b6682d132"
FTB_LIBRARY_1212 = "3e7de2621365a2975bff3b3227c9027b12469dec"
FTB_TEAMS_263 = "f193739f32c4c24da005bb5d879f93dea1f65a10"
FTB_LIBRARY_263 = "657ae2edc220bf8ce2d73a4cfd0ae574689a3e3c"
FTB_TEAMS_263_NEO = "3f4bed22e6e6e56e588c27c2dfc6697561b065e5"
FTB_LIBRARY_263_NEO = "8d47b795903f639edfd14fc48b9b5a3e92a9b2dd"
VANILLA_SERVER_FTB = {
    ("1.21.2", "fabric"): (FTB_TEAMS_1212, FTB_LIBRARY_1212),
    ("26.3", "fabric"): (FTB_TEAMS_263, FTB_LIBRARY_263),
    ("26.3", "neoforge"): (FTB_TEAMS_263_NEO, FTB_LIBRARY_263_NEO),
    ("26.4", "fabric"): (FTB_TEAMS_263, FTB_LIBRARY_263),
    ("26.4", "neoforge"): (FTB_TEAMS_263_NEO, FTB_LIBRARY_263_NEO),
}
FABRIC_ARCHITECTURY = {
    "1.20.2": ("10.1.20+fabric", "da44fd3468b79df5e9816ad17ceefb16f84731fe"),
    "1.20.3": ("11.1.17+fabric", "578b95d1c3631e614739fa4ac1ca773836950540"),
    "1.20.5": ("12.0.29+fabric", "35dca339319fd3024422137f599a144e02ee8726"),
    "1.21.2": ("14.0.4+fabric", "6f8664e55b37c1be7c415c0811215747329a5898"),
}
MAVEN_PROFILES = {
    # CurseForge tags 1902.2.9-build.61 as 1.19.1, but its mods.toml requires
    # Minecraft 1.19.2 and Forge 43.1.3. The 1900 line accepts Forge 42.
    ("1.19.1", "forge"): (("1900.2.7-build.56", "1900.2.8-build.59"), "1900.3.8-build.135"),
    ("1.19.3", "fabric"): (("1902.2.14-build.123", "1903.3.1-build.102"), "1903.4.0-build.183"),
    ("1.19.4", "fabric"): (TEAMS_1194, "1904.4.1-build.213"),
    ("1.19.4", "forge"): (TEAMS_1194, "1904.4.1-build.213"),
    ("1.20", "fabric"): (("2000.1.1-build.110",), "2000.1.1-build.218"),
    ("1.20", "forge"): (("2000.1.1-build.109", "2000.1.1-build.110"), "2000.1.1-build.218"),
    # SimpleChat bridges the advancement and NBT calls in these exact 2001 files.
    ("1.20.2", "fabric"): (("2001.3.2",), "2001.2.2"),
    # The 2004 Fabric files accept 1.20.3 and work with Architectury 11.1.17.
    ("1.20.3", "fabric"): (("2004.1.2",), "2004.2.2"),
    # SimpleChat bridges optional packet routing and message persistence on 1.20.5.
    ("1.20.5", "fabric"): (("2004.1.2",), "2004.2.2"),
    # The validated server adaptation is scoped to these FTB 1.21.1 binaries.
    ("1.21.2", "fabric"): (("2101.1.12",), "2101.1.37"),
    ("26.2", "fabric"): (TEAMS_262, "26.1.2.7"),
    ("26.3", "fabric"): (("26.1.2.5",), "26.1.2.7"),
    ("26.4", "fabric"): (("26.1.2.5",), "26.1.2.7"),
    # NeoForge 26.1.2.1 requires the loader to be strictly below 26.2.
    ("26.2", "neoforge"): (TEAMS_262[1:], "26.1.2.7"),
    ("26.3", "neoforge"): (("26.1.2.5",), "26.1.2.7"),
    ("26.4", "neoforge"): (("26.1.2.5",), "26.1.2.7"),
}
# The descriptor drops -SNAPSHOT. Pin the timestamped artifact, never a moving latest URL.
LIBRARY_SNAPSHOTS = {
    "1904.4.1-build.213": "20230518.071301-1",
    "2000.1.1-build.218": "20230614.163024-1",
}


def version_key(value):
    """Order numeric FTB builds and NeoForge prereleases without losing the original spelling."""
    value = value.split("+")[0].replace("-build.", ".")
    main, _, suffix = value.partition("-")
    parts = matrix.numbers(main)
    return parts + (0,) * (6 - len(parts)) + (0 if suffix else 1,)


def matches(version, expression):
    """Minecraft's Fabric predicates and Maven intervals used by the published mods."""
    if isinstance(expression, list):
        return any(matches(version, item) for item in expression)
    spec = expression.strip()
    if not spec or spec == "*":
        return True
    actual = version_key(version)
    if spec[0] in "([":
        if "," not in spec:
            return actual == version_key(spec[1:-1])
        start, end = spec[1:-1].split(",", 1)
        return (not start or actual > version_key(start) or spec[0] == "[" and actual == version_key(start)) and (
            not end or actual < version_key(end) or spec[-1] == "]" and actual == version_key(end))
    if " " in spec:
        return all(matches(version, part) for part in spec.split())
    op = re.match(r"^(?:>=|<=|>|<|=|~|\^)?", spec)[0]
    number = spec[len(op):]
    if number.endswith((".x", ".*")):
        prefix = matrix.numbers(number[:-2])
        return actual[:len(prefix)] == prefix
    expected = version_key(number)
    if op in ("~", "^"):
        places = 1 if op == "^" or "." not in number else 2
        return actual >= expected and actual[:places] == expected[:places]
    return {">=": actual >= expected, "<=": actual <= expected, ">": actual > expected,
            "<": actual < expected, "=": actual == expected, "": actual == expected}[op]


@cache
def publications(mod, fabric):
    project = PROJECTS[mod][0 if fabric else 1]
    data = json.loads(matrix.download(f"https://api.cfwidget.com/{project}"))
    if data["id"] != project or not data["files"]:
        raise ValueError(f"Unexpected project metadata for {project}")
    return data["files"]


@cache
def maven_versions(artifact):
    data = matrix.download(f"{MAVEN}/{artifact}/maven-metadata.xml")
    return {node.text for node in ET.fromstring(data).findall("versioning/versions/version")}


def candidates(mod, loader, game):
    """Keep the most recently published correction if the publisher reused a version."""
    files = {}
    for release in sorted(publications(mod, loader == "fabric"), key=lambda r: r["id"]):
        if game not in release["versions"] or release["type"] not in ("release", "beta", "alpha"):
            continue
        match = re.fullmatch(mod + r"-(?:(fabric|forge|neoforge)-)?(\d+(?:\.\d+)+(?:-build\.\d+)?)"
                             r"(?:-(fabric|forge|neoforge))?\.jar", release["name"])
        if not match:
            continue
        platform, version, classifier = match.groups()
        if (platform or classifier or loader) != loader:
            continue
        if not (platform or classifier) and loader.title() not in release["versions"] and (
                loader != "neoforge" or "NeoForge" not in release["versions"]):
            continue
        files[version] = (mod, loader, version, release["type"], release["id"], release["name"], release["filesize"])
    extra = MAVEN_PROFILES.get((game, loader))
    if extra:
        for version in extra[0] if mod == "ftb-teams" else (extra[1],):
            files.setdefault(version, (mod, loader, version, "maven", None, None, None))
    return [files[v] for v in sorted(files, key=version_key)]


@cache
def fetch(url, filename, sha1, size=None):
    if not re.fullmatch(r"[A-Za-z0-9_+.-]+\.jar", filename) or sha1 and not re.fullmatch("[0-9a-f]{40}", sha1):
        raise ValueError(f"Unexpected artifact metadata for {filename}")
    path = CACHE / sha1 / filename if sha1 else None
    if path and path.is_file() and hashlib.sha1(path.read_bytes()).hexdigest() == sha1:
        return path
    raw = matrix.download(url)
    actual = hashlib.sha1(raw).hexdigest()
    if sha1 and actual != sha1 or size is not None and len(raw) != size:
        raise ValueError(f"Checksum or size mismatch for {url}")
    path = CACHE / actual / filename
    if path.is_file() and hashlib.sha1(path.read_bytes()).hexdigest() == actual:
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(raw)
    staged = Path(tmp.name)
    try:
        staged.replace(path)
    except PermissionError:
        # On Windows another loader can already be reading this same artifact.
        if not path.is_file() or hashlib.sha1(path.read_bytes()).hexdigest() != actual:
            raise
    finally:
        staged.unlink(missing_ok=True)
    return path


@cache
def artifact(mod, loader, version, channel, file_id, published, size):
    module = f"{mod}-{loader}"
    stamp = LIBRARY_SNAPSHOTS.get(version) if mod == "ftb-library" and channel == "maven" else None
    coordinate = version + "-SNAPSHOT" if stamp else version
    filename = f"{module}-{version}" + (f"-{stamp}" if stamp else "") + ".jar"
    if channel == "maven" or coordinate in maven_versions(module):
        url = f"{MAVEN}/{module}/{coordinate}/{filename}"
        digest = matrix.download(url + ".sha1").decode("ascii").split()[0].lower()
    else:
        # Historical 1.16.5 files predate the split Fabric/Forge FTB Maven.
        # Verify their size against the publication and pin the observed SHA-1.
        filename = published
        url = f"https://edge.forgecdn.net/files/{file_id // 1000}/{file_id % 1000}/{filename}"
        digest = None
    # Forge's CurseForge and Maven ZIP encoders can differ by a few bytes.
    # Match the checksum of the exact Maven file being installed.
    path = fetch(url, filename, digest, None if digest else size)
    return {"id": mod.replace("-", ""), "version": version, "channel": channel,
            "url": url, "sha1": path.parent.name, "filename": filename}


LIBRARY = "dev/ftb/mods/ftblibrary/"


def class_info(data, reference_prefix=LIBRARY):
    """Read the JVM constant pool, supertypes and members without executing mod code."""
    count = struct.unpack_from(">H", data, 8)[0]
    pos, index = 10, 1
    pool = [None] * count
    references = []
    while index < count:
        tag = data[pos]
        pos += 1
        if tag == 1:
            length = struct.unpack_from(">H", data, pos)[0]
            pos += 2
            pool[index] = data[pos:pos + length].decode("utf-8", "replace")
            pos += length
        elif tag == 7:  # Class
            pool[index] = struct.unpack_from(">H", data, pos)[0]
            pos += 2
        elif tag in (9, 10, 11, 12):  # Fieldref, Methodref, InterfaceMethodref, NameAndType
            pool[index] = struct.unpack_from(">HH", data, pos)
            if tag != 12:
                references.append(pool[index])
            pos += 4
        else:
            pos += {3: 4, 4: 4, 5: 8, 6: 8, 8: 2,
                    15: 3, 16: 2, 17: 4, 18: 4, 19: 2, 20: 2}[tag]
            index += int(tag in (5, 6))
        index += 1
    parent, count = struct.unpack_from(">HH", data, pos + 4)
    pos += 8
    parents = [parent, *struct.unpack_from(f">{count}H", data, pos)]
    bases = [pool[pool[i]] for i in parents if i]
    pos += count * 2
    members = {}
    for is_method in (False, True):
        count = struct.unpack_from(">H", data, pos)[0]
        pos += 2
        for _ in range(count):
            flags, name, descriptor, attributes = struct.unpack_from(">HHHH", data, pos)
            pos += 8
            if not flags & 2:  # Exclude private members.
                members[pool[name], pool[descriptor]] = flags
            for _ in range(attributes):
                pos += 6 + struct.unpack_from(">I", data, pos + 2)[0]
    uses = set()
    for owner, pair in references:
        cls = pool[pool[owner]]
        if cls.startswith(reference_prefix):
            name, descriptor = pool[pair]
            uses.add((cls, pool[name], pool[descriptor]))
    return bases, members, uses


def members(archive, name):
    key = f"dev/ftb/mods/ftbteams/{name}.class"
    if key not in archive.namelist():
        return set()
    _, declarations, _ = class_info(archive.read(key))
    return {(method, descriptor[1:descriptor.index(")")], bool(flags & 8))
            for (method, descriptor), flags in declarations.items() if flags & 1 and descriptor.startswith("(")}


@cache
def library_references(path):
    uses = set()
    with zipfile.ZipFile(path) as archive:
        for name in archive.namelist():
            if name.endswith(".class") and "/client/" not in name and "/gui/" not in name:
                data = archive.read(name)
                if LIBRARY.encode() in data:
                    uses.update(class_info(data)[2])
    return uses


@lru_cache(maxsize=8)
def library_classes(path):
    with zipfile.ZipFile(path) as archive:
        return {name[:-6]: class_info(archive.read(name))[:2] for name in archive.namelist()
                if name.startswith(LIBRARY) and name.endswith(".class")}


def available(classes, owner, member, descriptor):
    """Check FTB-owned symbols. Methods inherited from external APIs are resolved by the server."""
    if owner not in classes:
        return not owner.startswith(LIBRARY) and owner != "java/lang/Object"
    bases, declared = classes[owner]
    if (member, descriptor) in declared:
        return True
    return member != "<init>" and any(available(classes, base, member, descriptor) for base in bases)


@cache
def linked(teams, library):
    # In 1.16.5 the broad >=1.0.0 constraint spans incompatible versions:
    # OrderedCompoundTag was renamed to SNBTCompoundTag, and withLinks appeared later.
    classes = library_classes(library)
    return all(available(classes, *reference) for reference in library_references(teams))


@cache
def neoforge_sync_supported(path, mod):
    """Check the login path used by NeoForge 20.6 and 21.0/21.1 with vanilla clients."""
    with zipfile.ZipFile(path) as archive:
        if mod == "ftbteams":
            manager = archive.read("dev/ftb/mods/ftbteams/data/TeamManagerImpl.class")
            calls = class_info(manager, ("dev/architectury/networking/", LIBRARY))[2]
            # Before 2101.1.5, syncAllToPlayer sent sync_teams without checking
            # the client channel. 2101.1.3/.4 used the helper for chat only.
            if any(owner == "dev/architectury/networking/NetworkManager" and method == "sendToPlayer"
                   for owner, method, _ in calls):
                return False
            return any(owner == LIBRARY + "util/NetworkHelper" and method == "sendTo"
                       for owner, method, _ in calls)
        helper = LIBRARY + "util/neoforge/NetworkHelperImpl.class"
        if helper not in archive.namelist():
            return False
        calls = class_info(archive.read(helper), "net/minecraft/server/network/")[2]
        return any(method == "hasChannel" for _, method, _ in calls)


def supported_api(archive):
    uuid = "Ljava/util/UUID;"
    if ("api", "", True) in members(archive, "api/FTBTeamsAPI"):
        return (("getManager", "", False) in members(archive, "api/FTBTeamsAPI$API")
                and ("getTeamForPlayerID", uuid, False) in members(archive, "api/TeamManager")
                and {("getName", "", False), ("isPlayerTeam", "", False)} <= members(archive, "api/Team"))
    return (("getPlayerTeam", uuid, True) in members(archive, "FTBTeamsAPI")
            and {("getType", "", False), ("getDisplayName", "", False)} <= members(archive, "data/TeamBase")
            and ("isPlayer", "", False) in members(archive, "data/TeamType"))


def forge_descriptor(text):
    """Extract the simple scalar fields used in the Forge/NeoForge descriptors, including on Python 3.10."""
    def fields(section):
        return dict(re.findall(r'''(?m)^\s*(\w+)\s*=\s*["']?([^"'#\s]+)''', section))

    sections = re.split(r"(?m)^\s*\[\[dependencies\.[^]]+\]\]", text)
    info = fields(sections[0])
    required = {}
    for section in sections[1:]:
        dep = fields(section)
        if dep.get("mandatory") == "true" or dep.get("type") == "required":
            required[dep["modId"]] = dep.get("versionRange", "*")
    return info["modId"], info["version"], required


@cache
def inspect_jar(sha1, filename, mod):
    with zipfile.ZipFile(CACHE / sha1 / filename) as archive:
        names = set(archive.namelist())
        if "fabric.mod.json" in names:
            data = json.loads(archive.read("fabric.mod.json"))
            identifier, version, required = data["id"], data["version"], data.get("depends", {})
            platform = "fabric"
        elif "quilt.mod.json" in names:
            data = json.loads(archive.read("quilt.mod.json"))["quilt_loader"]
            identifier, version, required, platform = data["id"], data["version"], {}, "quilt"
        else:
            key = next(k for k in ("META-INF/neoforge.mods.toml", "META-INF/mods.toml") if k in names)
            identifier, version, required = forge_descriptor(archive.read(key).decode("utf-8"))
            platform = "neoforge" if key.endswith("neoforge.mods.toml") or "neoforge" in required else "forge"
        java = max((int.from_bytes(archive.read(n)[6:8], "big") - 44 for n in names
                    if n.endswith(".class") and not n.startswith("META-INF/")), default=0)
        api = mod != "ftbteams" or supported_api(archive)
    return identifier, version, required, platform, java, api


def inspect(file):
    return inspect_jar(file["sha1"], file["filename"], file["id"])


def compatible(row, item):
    identifier, version, required, platform, java, api = inspect(item)
    loader = platform_for(row)
    if identifier != item["id"] or platform != loader or java > row["java"] or not api:
        return False
    if item["id"].startswith("ftb") and version != item["version"] and not version.startswith("$"):
        return False
    if not matches(row["minecraft"], required.get("minecraft", "*")):
        return False
    if not matches(str(row["java"]), required.get("java", "*")):
        return False
    if loader == "fabric":
        return modrinth.supports(row, {"fabricloader": required.get("fabricloader", "*")})
    return matches(row["loaderVersion"], required.get(loader, "*"))


def platform_for(row):
    if row["loader"] == "quilt":
        return "fabric"
    if row["id"] == "1.20.1-neoforge":
        return "forge"
    return row["loader"]


def architectury(row, predicates):
    # FTB Teams and Library 1900 use the two-argument CommandRegistrationEvent.
    # Architectury 6 adds CommandBuildContext and fails with AbstractMethodError.
    # 5.12.42 still accepts MC 1.19.1 in mods.toml, unlike 5.12.44 and later.
    legacy = row["id"] == "1.19.1-forge"
    fabric_pin = FABRIC_ARCHITECTURY.get(row["minecraft"]) if platform_for(row) == "fabric" else None
    for version in reversed(modrinth.releases(ARCHITECTURY)):
        if platform_for(row) not in version["loaders"]:
            continue
        if legacy:
            if version["version_number"] != "5.12.42+forge":
                continue
        elif fabric_pin:
            # Use the tested Architectury files even if release tags omit the target.
            if version["version_number"] != fabric_pin[0]:
                continue
        elif row["minecraft"] not in version["game_versions"]:
            continue
        if not all(matches(version["version_number"], predicate) for predicate in predicates):
            continue
        item = {"id": "architectury", "channel": "release", **modrinth.artifact(version)}
        if fabric_pin and item["sha1"] != fabric_pin[1]:
            raise ValueError(f"The verified Architectury file changed for {row['id']}")
        modrinth.checked_jar(item)
        if compatible(row, item):
            return item
    return None


@cache
def server_api(game, loader, version, java):
    # With FTB Teams, QSL Registry Sync requires modded clients on Quilt 1.20.1.
    # Use Fabric API directly, respecting the version of Fabric Loader Quilt provides.
    if loader == "quilt":
        version = modrinth.fabric_loader_provided(version)
    row = dict(minecraft=game, loader="fabric", loaderVersion=version, java=java)
    api = modrinth.fabric_api(game, "fabric", row=row)
    if api and modrinth.supports(row, modrinth.api_constraints(modrinth.checked_jar(api))):
        return api
    return None


@cache
def enforces_registry_sync(api):
    """Only newer Fabric API disconnects a vanilla client for required registry changes."""
    with zipfile.ZipFile(api) as archive:
        module = next(n for n in archive.namelist() if n.startswith("META-INF/jars/fabric-registry-sync-v0-"))
        with zipfile.ZipFile(io.BytesIO(archive.read(module))) as sync:
            manager = sync.read("net/fabricmc/fabric/impl/registry/sync/RegistrySyncManager.class")
            return b"areAllRegistriesOptional" in manager


def needs_fabric_client(teams, dependencies):
    # Quilt uses the same Fabric API jar. FTB Teams adds its own command
    # arguments to COMMAND_ARGUMENT_TYPE, a synced, non-optional registry.
    api = next((d for d in dependencies if d["id"] == "fabric-api"), None)
    if not api or not enforces_registry_sync(CACHE / api["sha1"] / api["filename"]):
        return False
    with zipfile.ZipFile(CACHE / teams["sha1"] / teams["filename"]) as archive:
        initializer = archive.read("dev/ftb/mods/ftbteams/fabric/FTBTeamsFabric.class")
        registry = "net/fabricmc/fabric/api/command/v2/ArgumentTypeRegistry"
        return any(owner == registry and method == "registerArgumentType"
                   for owner, method, _ in class_info(initializer, registry)[2])


def dependencies(row, teams, libraries):
    requirements = inspect(teams)[2]
    verified_1202 = (row["minecraft"] == "1.20.2" and platform_for(row) == "fabric"
                     and teams["sha1"] == FTB_TEAMS_1202)
    verified_2004 = (row["minecraft"] in ("1.20.3", "1.20.5") and platform_for(row) == "fabric"
                     and teams["sha1"] == FTB_TEAMS_2004)
    patched_library = server_patch_library(row, teams)
    ordered = list(libraries)
    while ordered:
        candidate = ordered.pop(0)
        if not matches(candidate[2], requirements.get("ftblibrary", "*")):
            continue
        library = artifact(*candidate)
        if verified_1202 and library["sha1"] != FTB_LIBRARY_1202:
            continue
        if verified_2004 and library["sha1"] != FTB_LIBRARY_2004:
            continue
        if patched_library and library["sha1"] != patched_library:
            continue
        if not compatible(row, library):
            continue
        if not linked(CACHE / teams["sha1"] / teams["filename"], CACHE / library["sha1"] / library["filename"]):
            # A removed API calls for trying the earliest published dependencies,
            # including matching alphas from the same period.
            ordered.sort(key=lambda item: version_key(item[2]))
            continue
        result = []
        specs = [requirements, inspect(library)[2]]
        bounds = [r["architectury"] for r in specs if "architectury" in r]
        if bounds:
            arch = architectury(row, bounds)
            if not arch:
                continue
            result.append(arch)
            specs.append(inspect(arch)[2])
        if platform_for(row) == "fabric":
            api = (modrinth.ftb_1203_fabric_api(row) if verified_2004 and row["minecraft"] == "1.20.3"
                   else server_api(row["minecraft"], row["loader"], row["loaderVersion"], row["java"]))
            if not api:
                continue
            if not all(matches(api["version"], r[k]) for r in specs for k in ("fabric", "fabric-api") if k in r):
                continue
            result.insert(0, {"channel": "release", **api})
        result.append(library)
        return result
    return None


@cache
def mandatory_neo_channels(path):
    # FTB Library 26.1 registers its own required NeoForge payloads, before
    # FTB Teams sends anything. Vanilla clients are rejected at configuration.
    prefix = LIBRARY + "neoforge/"
    classes = [prefix + "FTBLibraryNeoForge.class", prefix + "platform/networking/NeoNetworkRegistryImpl.class"]
    with zipfile.ZipFile(path) as jar:
        if not all(name in jar.namelist() for name in classes):
            return False
        setup, registry = (jar.read(name) for name in classes)
    return (b"registrar" in setup and b"playToClient" in registry
            and b"optional" not in setup and b"optional" not in registry)


def needs_neoforge_client(row, profile):
    if row["loader"] != "neoforge":
        return False
    if row["minecraft"] in ("26.1", "26.1.1", "26.1.2", "26.2"):
        return any(mandatory_neo_channels(CACHE / file["sha1"] / file["filename"])
                   for file in profile["dependencies"] if file["id"] == "ftblibrary")
    return (row["minecraft"] in ("1.20.6", "1.21", "1.21.1")
            and any(not neoforge_sync_supported(CACHE / item["sha1"] / item["filename"], item["id"])
                    for item in (profile, *profile["dependencies"]) if item["id"] in ("ftbteams", "ftblibrary")))


def server_patch_library(row, entry):
    pair = VANILLA_SERVER_FTB.get((row["minecraft"], platform_for(row)))
    return pair[1] if pair and entry["sha1"] == pair[0] else None


def discover(rows):
    """Return exact game/loader candidates, ordered by version rather than upload date."""
    rows = list(rows.values() if isinstance(rows, dict) else rows)
    targets = {}
    for row in rows:
        game = row["minecraft"]
        platform = platform_for(row)
        if (game, platform) not in targets:
            teams = candidates("ftb-teams", platform, game)
            libraries = candidates("ftb-library", platform, game) if teams else []
            libraries.sort(key=lambda item: (item[3] != "release", version_key(item[2])))
            targets[game, platform] = teams, libraries

    def resolve(row):
        teams, libraries = targets[row["minecraft"], platform_for(row)]
        selected = []
        for file in teams:
            entry = artifact(*file)
            if (row["minecraft"] == "1.20.5" and platform_for(row) == "fabric"
                    and entry["sha1"] != FTB_TEAMS_2004):
                continue
            patched_library = server_patch_library(row, entry)
            if (row["minecraft"], platform_for(row)) in VANILLA_SERVER_FTB and not patched_library:
                continue
            if (row["minecraft"] == "1.20.2" and platform_for(row) == "fabric"
                    and version_key(entry["version"])[0] == 2001 and entry["sha1"] != FTB_TEAMS_1202):
                continue
            # The 2001 branch crashes while serializing AdvancementHolder on 1.20.3.
            if (row["minecraft"] == "1.20.3" and platform_for(row) == "fabric"
                    and version_key(entry["version"])[0] == 2001):
                continue
            if not compatible(row, entry):
                continue
            deps = dependencies(row, entry, libraries)
            if deps:
                profile = {**entry, "dependencies": deps}
                if not patched_library and needs_fabric_client(entry, deps):
                    profile["client"] = "fabric-registry-sync"
                elif not patched_library and needs_neoforge_client(row, profile):
                    profile["client"] = "neoforge-ftbteams"
                selected.append(profile)
        return row["id"], selected

    with ThreadPoolExecutor(max_workers=7) as pool:
        files = sorted({file for teams, _ in targets.values() for file in teams})
        list(pool.map(lambda file: artifact(*file), files))
        return dict(pool.map(resolve, rows))


if __name__ == "__main__":
    catalog = discover(json.loads(matrix.MATRIX.read_bytes())["targets"])
    matrix.write(OUTPUT, json.dumps(catalog, ensure_ascii=False, indent=2) + "\n")
    print(f"FTB Teams: {sum(bool(v) for v in catalog.values())} targets, {sum(map(len, catalog.values()))} versions")
