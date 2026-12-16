"""Stable LuckPerms releases with exact Minecraft tags, plus verified Fabric API dependencies."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.parse import unquote, urlsplit
import zipfile

import matrix

CACHE = matrix.ROOT / "build/integration-cache"
REPORT = matrix.ROOT / "build/luckperms-versions.json"
LP = "Vebnzrzj"
FAPI = "P7dR8mSH"
QFAPI = "qvIfYCYJ"


def numbers(version):
    match = re.match(r"[vV]?(\d+(?:\.\d+)*)", version)
    if not match:
        raise ValueError(f"Unrecognized version {version!r}")
    return tuple(map(int, match[1].split(".")))


@lru_cache(maxsize=None)
def releases(project):
    records = json.loads(matrix.download(f"https://api.modrinth.com/v2/project/{project}/version"))
    if not records:
        raise ValueError(f"Empty release list for {project}")
    return sorted((r for r in records if r["project_id"] == project
                   and r["status"] == "listed"
                   and (r["version_type"] == "release" or project == LP and r["version_type"] == "beta")
                   and (project == LP or not re.search(r"(?i)(?:alpha|beta|snapshot|[.-]rc\d*)", r["version_number"]))),
                  key=lambda r: (numbers(r["version_number"]), r["date_published"], r["id"]))


def artifact(record):
    files = record["files"]
    selected = files[0] if len(files) == 1 else next(f for f in files if f["primary"])
    url = urlsplit(selected["url"])
    name = unquote(selected["filename"])
    if (url.scheme != "https" or url.netloc != "cdn.modrinth.com"
            or not url.path.startswith(f"/data/{record['project_id']}/versions/")
            or not re.fullmatch(r"[\w.+-]+\.jar", name) or not re.fullmatch(r"[a-f0-9]{40}", selected["hashes"]["sha1"])):
        raise ValueError(f"Untrusted Modrinth artifact for {record['id']}")
    return dict(version=record["version_number"], url=selected["url"],
                filename=name, sha1=selected["hashes"]["sha1"])


def checked_jar(item):
    if not re.fullmatch("[0-9a-f]{40}", item["sha1"]) or not re.fullmatch(r"[\w.+-]+\.jar", item["filename"]):
        raise ValueError("Unsafe artifact path")
    dest = CACHE / item["sha1"] / item["filename"]
    data = dest.read_bytes() if dest.exists() else matrix.download(item["url"])
    if hashlib.sha1(data).hexdigest() != item["sha1"]:
        raise ValueError(f"SHA-1 mismatch for {item['filename']}")
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as tmp:
            tmp.write(data)
        staged = Path(tmp.name)
        try:
            staged.replace(dest)
        except PermissionError:
            # Windows can refuse replacement while another worker reads the same verified file.
            if not dest.is_file() or hashlib.sha1(dest.read_bytes()).hexdigest() != item["sha1"]:
                raise
        finally:
            staged.unlink(missing_ok=True)
    return dest


@lru_cache(maxsize=None)
def fabric_loader_provided(quilt_version):
    # Quilt's own version is not the API level it offers to Fabric mods.
    if quilt_version == "0.30.2":
        # quilt.mod.json, org.quiltmc:quilt-loader:0.30.2, SHA1 6d9a96b5d366ea2d7c008a182c5148080dadfacb
        return "0.19.5"
    name = f"quilt-loader-{quilt_version}.jar"
    url = f"https://maven.quiltmc.org/repository/release/org/quiltmc/quilt-loader/{quilt_version}/{name}"
    sha = matrix.download(url + ".sha1").decode("ascii").strip()
    if not re.fullmatch("[a-f0-9]{40}", sha):
        raise ValueError(f"Invalid Quilt loader checksum for {quilt_version}")
    path = checked_jar(dict(filename=name, url=url, sha1=sha))
    with zipfile.ZipFile(path) as archive:
        provides = json.loads(archive.read("quilt.mod.json"))["quilt_loader"]["provides"]
    return next(p["version"] for p in provides if isinstance(p, dict) and p["id"] == "fabricloader")


def accepts(version, constraint):
    """Check stable game/loader versions against the bounds used in these Fabric descriptors."""
    if isinstance(constraint, list):
        return any(accepts(version, c) for c in constraint)
    if isinstance(constraint, dict):
        return all(accepts(version, c) for c in constraint["all"])
    actual = numbers(str(version))
    for clause in constraint.split():
        if clause == "*":
            continue
        match = re.fullmatch(r"(>=|<=|>|<|=|~|\^)?(\d+(?:\.\d+)*)(-.*)?", clause)
        if not match:
            raise ValueError(f"Unknown dependency range {constraint}")
        op, wanted, pre = match.groups()
        target = numbers(wanted)
        cmp = (actual + (0,) * (4 - len(actual)), target + (0,) * (4 - len(target)))
        a, b = cmp
        if not {">=": a >= b, ">": a > b or (pre and a == b),
                "<": a < b, "<=": a < b or (not pre and a == b),
                "=": not pre and a == b, "~": a >= b and a[:2] == b[:2],
                "^": a >= b and a[0] == b[0]}[op or "="]:
            return False
    return True


@lru_cache(maxsize=None)
def api_constraints(path):
    with zipfile.ZipFile(path) as archive:
        if "quilt.mod.json" in archive.namelist():
            data = json.loads(archive.read("quilt.mod.json"))["quilt_loader"]
            return {d["id"]: d["versions"] for d in data["depends"]
                    if isinstance(d, dict) and "versions" in d and "id" in d}
        return json.loads(archive.read("fabric.mod.json"))["depends"]


def supports(row, constraints):
    loader = row["loaderVersion"]
    if row["loader"] == "quilt" and "fabricloader" in constraints:
        loader = fabric_loader_provided(loader)
    versions = {"java": row["java"], "minecraft": row["minecraft"], "fabricloader": loader,
                "quilt_loader": row["loaderVersion"]}
    return all(accepts(value, constraints.get(key, "*")) for key, value in versions.items())


@lru_cache(maxsize=None)
def _fabric_api(mc, loader, loader_version, java):
    row = dict(minecraft=mc, loader=loader, loaderVersion=loader_version, java=java)
    # Use one Fabric API for both mods on Quilt 1.20 and 1.20.1. Mixing it with
    # QFAPI duplicates providers, and QSL requires registry sync on 1.20.1.
    for project in ((QFAPI, FAPI) if loader == "quilt" and mc not in ("1.20", "1.20.1") else (FAPI,)):
        platform = "quilt" if project == QFAPI else "fabric"
        for record in reversed(releases(project)):
            if platform in record["loaders"] and mc in record["game_versions"]:
                item = artifact(record)
                # For historical versions the pinned loaders exceed the observed requirements.
                # Check the actual descriptor on the new Loader 0.20 boundary and for older pins.
                offered = fabric_loader_provided(loader_version) if loader == "quilt" else loader_version
                inspect = (numbers(mc) >= (26, 4) or numbers(offered) < (0, 19, 5)
                           or project == QFAPI and numbers(loader_version) < (0, 25, 0))
                if not inspect or supports(row, api_constraints(checked_jar(item))):
                    return {"id": "qfapi" if project == QFAPI else "fabric-api", **item}
    return None


def fabric_api(mc, loader, *, row=None):
    """Newest stable dependency for the exact loader in the pinned matrix."""
    if loader not in {"fabric", "quilt"}:
        return None
    candidates = [row] if row is not None else json.loads(matrix.MATRIX.read_bytes())["targets"]
    for candidate in candidates:
        if candidate["loader"] == loader and candidate["minecraft"] == mc:
            return _fabric_api(mc, loader, candidate["loaderVersion"], candidate["java"])
    return None


def ftb_1203_fabric_api(row):
    """Use the verified shared Fabric API on 1.20.3 for FTB Teams and LuckPerms."""
    for record in releases(FAPI):
        if record["id"] == "BPX6fK06":
            item = artifact(record)
            if item["sha1"] != "a21f3c7e700b9fc3a28e896979a07ec489507143":
                raise ValueError("The verified 1.20.3 Fabric API file changed")
            if not supports(row, api_constraints(checked_jar(item))):
                raise ValueError(f"The shared Fabric API is incompatible with {row['id']}")
            return {"id": "fabric-api", **item}
    raise ValueError("Missing verified Fabric API file for FTB Teams on 1.20.3")


# The public LuckPerms endpoint https://metadata.luckperms.net/data/all offers
# only latest builds without game tags or checksums. Project 431733 on CurseForge
# contains releases missing from the author's Modrinth project. Each file id can be
# reviewed at https://www.curseforge.com/minecraft/mc-mods/luckperms/files/<id>.
# These are release records, not a second list of SimpleChat targets.
ARCHIVE = (
    (3807225, "fabric", "5.4.25", ("1.18", "1.18.1", "1.18.2"), "release", "5e6eeabca956a2052f52f076c0ff95f02a83f578"),
    (3828830, "fabric", "5.4.28", ("1.19",), "release", "5f05cacc9a91d00b024b0b7859c8717ff3cf674b"),
    # Same bytes as Modrinth 5.4.65 but the publisher also explicitly tagged 1.19.4 here.
    (4435083, "fabric", "5.4.65", ("1.19.4",), "release", "dad41d9fef2971217246086a96de32b0cb594702"),
    (3807269, "forge", "5.4.25", ("1.18.2",), "beta", "afda7f7651f5ec7845dc816be80e4a2f75a1db32"),
    (3828099, "forge", "5.4.26", ("1.18.2",), "beta", "e00d44c8beb4cbf5f109e9c5c649b8b526a9f5a8"),
)

# Server login checks on 1.21.1 caught both defects. 5.4.145 ships the same
# three capability/listener class files as 5.4.140. The author removed the
# attachment code: https://github.com/LuckPerms/LuckPerms/pull/4002#issuecomment-2518524542
LOGIN_HANG = "AsyncConfigurationTask does not signal finishCurrentTask, blocking player login"
LOGIN_CRASH = "UserCapabilityImpl.assertInitialised fails during NeoForgeConnectionListener.onPlayerLoggedIn"
NEOFORGE_FIXES = {(5, 4, 139): LOGIN_HANG, (5, 4, 140): LOGIN_CRASH, (5, 4, 145): LOGIN_CRASH}

# Forge 50+ uses Mojang names. These exact published files call an SRG method
# from UserCapability.<clinit> on player login, even after a Forge handshake.
FORGE_LOGIN_CRASH = "UserCapability needs the ResourceLocation.m_339182_ alias on named Forge"
FORGE_UNMAPPED = "Unmapped Commands.literal and other Mojang names in the Forge 46 server jar"
FORGE_120_DEV = "32dcd3fa08db7d1dbd3fc0ec9d21c09eb1ada95e"  # 5.4.83, not remapped to SRG
FORGE_SRG_FILES = {
    "189203257a323334c85ce71a3e1d521bfecc63ed",  # 5.4.133
    "0ffa0008c047b9890e58b74791c0d9ba32a4a8e5",  # 5.4.139
    "3784d241e9a538a8701efb12f90d322c496f16b9",  # 5.4.140
    "389a2330f873afb9f3a52181c71939f97215be5a",  # 5.4.145
    "1c4bb4e8aa046f6854ccdc6ba18a6205cc634392",  # 5.4.150
    "ccb3062b23c8eb63ba3986dab79a97432a6057c5",  # 5.4.158
    "0c0c40636828d10743ae9036214853ce612d9dfa",  # 5.5.0
    "e406634e45cf2a5696e95c244c30c92ca609e026",  # 5.5.4
}

# The published game tags span two incompatible versions of class_2170.method_9249.
# The injection is required. Both the refmap target and the handler have to match.
COMMAND_ARGUMENTS = "CommandManagerMixin targets ParseResults but Minecraft 1.19 takes class_2168"
COMMAND_CALLBACK = "CommandManagerMixin uses CallbackInfoReturnable for void method_9249"


# Exact out-of-tag exceptions only. Never infer ports from nearby versions,
# an open-ended manifest, or a shared network protocol.
NEO_1214 = "759db7921f7ee0ba4e90166e04f3a637dd4305da"  # 5.4.158, AddServerReloadListenersEvent
NEO_54149 = "b2c9998b51fe1dcfdff85caac58874c20fa9e6c0"
NEO_54150 = "fe155d730150d7ee4d707916ed23efe99fdeaac3"
NEO_RESOURCE_BRIDGE = (("1.21.3", NEO_54149), ("1.21.4", NEO_54150))
ADDITIONAL_FILES = {
    # 5.4.149 and 5.4.150 no longer require NeoForge's user capability.
    # SimpleChat supplies both ResourceLocation factories on 1.20.5/6.
    ("neoforge", "1.20.5"): ((20, 5, 21), NEO_RESOURCE_BRIDGE),
    ("neoforge", "1.20.6"): ((20, 6, 144), NEO_RESOURCE_BRIDGE),
    ("neoforge", "1.21.4"): ((21, 4, 84), (("1.21.5", NEO_1214),)),
    ("fabric", "1.21.2"): ((), (("1.21.3", "fd2588b3588bfd0ef7a18fb20037abeafced4e18"),)),
    ("neoforge", "1.21.2"): ((), (("1.21.3", "7da3b6a9d48826e042f1ee425ac28718b602593e"),
                                  ("1.21.3", NEO_54149))),
}
NEO_LOGIN_HOOKS = ("1.21", "1.21.1", "1.21.2", "1.21.3")
NEO_BREAKS = {
    ("1.21.4", (5, 4, 150)): ((21, 4, 84), "AddReloadListenerEvent"),
    ("1.21.5", (5, 4, 158)): ((21, 5, 7), "NeoForgeConfig.SERVER"),
    ("26.3", (5, 5, 85)): ((26, 3, 0, 37), "NeoForgeServerConfig"),
}


def incompatibility(kind, mc, version, loader_version=None):
    if kind == "neoforge" and mc not in NEO_LOGIN_HOOKS:
        change = NEO_BREAKS.get((mc, version))
        if change and loader_version and numbers(loader_version) >= change[0]:
            return f"{change[1]} is missing from NeoForge {loader_version}"
        return NEOFORGE_FIXES.get(version)
    if kind == "fabric":
        if mc == "1.19" and version in {(5, 4, n) for n in (46, 57, 60, 65, 66)}:
            return COMMAND_ARGUMENTS
        if mc in ("1.20.3", "1.20.4") and version in {(5, 4, 111), (5, 4, 112)}:
            return COMMAND_CALLBACK
    return None


def published():
    for file_id, platform, ver, games, channel, sha in ARCHIVE:
        name = f"LuckPerms-{platform.title()}-{ver}.jar"
        url = f"https://edge.forgecdn.net/files/{file_id // 1000}/{file_id % 1000}/{name}"
        yield platform, games, dict(id="luckperms", version=ver, channel=channel, filename=name, url=url, sha1=sha)
    for entry in releases(LP):
        for loader in ("fabric", "forge", "neoforge"):
            if loader in entry["loaders"]:
                # An unmodelled required extra must be reviewed before publishing the candidate.
                if any(dep["dependency_type"] == "required" and dep.get("project_id") != FAPI
                       for dep in entry["dependencies"]):
                    raise ValueError(f"Unknown required dependency in {entry['id']}")
                yield loader, entry["game_versions"], dict(id="luckperms", channel=entry["version_type"],
                                                           **artifact(entry))


def platform(row):
    if row["loader"] == "quilt":
        return "fabric"
    if (row["loader"] == "neoforge" and row["minecraft"] == "1.20.1"
            and row.get("artifact", "").startswith("net.neoforged:forge:")):
        return "forge"
    return row["loader"]


def discover(rows, *, excluded=None):
    """Return candidates by target, never interpreting an absent game tag as a wildcard.

    Both projects use one binary per platform. A release tag is evidence for
    selecting a candidate, not proof of a successful SimpleChat server test.
    """
    by_game = {}
    for kind, games, item in published():
        for game in games:
            by_game.setdefault((kind, game), {})[item["sha1"]] = item
    result = {}
    for row in rows.values() if isinstance(rows, dict) else rows:
        key = row["id"]
        mc = row["minecraft"]
        kind = platform(row)
        result[key] = []
        candidates = by_game.get((kind, mc), {}).copy()
        extra = ADDITIONAL_FILES.get((kind, mc))
        if extra and numbers(row["loaderVersion"]) >= extra[0]:
            for source, digest in extra[1]:
                alternate = by_game.get((kind, source), {}).get(digest)
                if alternate:
                    candidates[digest] = alternate
        pool = candidates.values()
        if not pool:
            continue
        dep = None
        if kind == "fabric":
            dep = ftb_1203_fabric_api(row) if mc == "1.20.3" else fabric_api(mc, row["loader"], row=row)
            if dep is None:
                continue
        eligible = []
        for item in pool:
            version = numbers(item["version"])
            reason = incompatibility(kind, mc, version, row["loaderVersion"])
            if kind == "forge" and mc == "1.20" and item["sha1"] == FORGE_120_DEV:
                reason = FORGE_UNMAPPED
            if reason:
                if excluded is not None:
                    excluded.append({"target": key, **item, "reason": reason})
                continue
            if kind == "forge":
                # Checked directly in the two old CurseForge beta files, first
                # Forge release 5.4.36 and recent Forge META-INF/mods.toml.
                minimum = (40, 1, 20) if version in {(5, 4, 25), (5, 4, 26)} else (41,)
                if numbers(row["loaderVersion"]) < minimum:
                    continue
            if kind == "fabric":
                offered = fabric_loader_provided(row["loaderVersion"]) if row["loader"] == "quilt" else row["loaderVersion"]
                if numbers(offered) < (0, 9, 0):
                    continue
            candidate = dict(item)
            if kind == "forge" and item["sha1"] in FORGE_SRG_FILES and version < (5, 4, 158):
                candidate["client"] = "forge-luckperms"
            if dep:
                candidate["dependencies"] = [dict(dep)]
            eligible.append(candidate)
        stable = [v for v in eligible if v["channel"] == "release"]
        result[key] = sorted(stable or eligible, key=lambda v: (numbers(v["version"]), v["sha1"]))
    return result


@lru_cache(maxsize=None)
def verify_api(path):
    # Check the signatures used reflectively by LuckPermsIntegration.java. javap
    # reads class files without loading the mod or running its static initializers.
    api = "net.luckperms.api."
    expected = {
        "LuckPermsProvider": [f"static {api}LuckPerms get()"],
        "LuckPerms": [f"{api}model.user.UserManager getUserManager()"],
        "model.user.UserManager": [f"{api}model.user.User getUser(java.util.UUID)"],
        "model.user.User": ["java.lang.String getPrimaryGroup()"],
        "model.PermissionHolder": [f"{api}cacheddata.CachedDataManager getCachedData()"],
        "cacheddata.CachedDataManager": [f"{api}cacheddata.CachedMetaData getMetaData()"],
        "cacheddata.CachedMetaData": ["java.lang.String getPrefix()", "java.lang.String getSuffix()"],
    }
    listing = subprocess.check_output(["javap", "-public", "-classpath", str(path),
                                       *(api + name for name in expected)], encoding="utf-8")
    for name, methods in expected.items():
        section = re.search(r"\b(?:class|interface) " + re.escape(api + name) + r"\b[^{]*\{([^}]*)}", listing)
        if not section or any(signature + ";" not in section[1] for signature in methods):
            raise ValueError(f"{path.name} lacks required LuckPerms v5 API in {name}")


def modules(archive):
    provided = {}
    for name in archive.namelist():
        if not name.endswith(".jar"):
            continue
        with zipfile.ZipFile(io.BytesIO(archive.read(name))) as nested:
            for descriptor in ("quilt.mod.json", "fabric.mod.json"):
                if descriptor in nested.namelist():
                    data = json.loads(nested.read(descriptor))
                    mod = data.get("quilt_loader", data)
                    provided[mod["id"]] = mod["version"]
                    for p in mod.get("provides", []):
                        if isinstance(p, str):
                            provided[p] = mod["version"]
                        else:
                            provided[p["id"]] = p.get("version", mod["version"])
    return provided


def verify_java(jar, java):
    for name in jar.namelist():
        if name.startswith(("me/lucko/luckperms/", "net/luckperms/api/")) and name.endswith(".class"):
            with jar.open(name) as stream:
                major = int.from_bytes(stream.read(8)[6:8], "big")
            if major > 44 + java:
                raise ValueError(f"{name} requires newer Java than {java}")
        if name.endswith(".jarinjar"):
            with zipfile.ZipFile(io.BytesIO(jar.read(name))) as nested:
                verify_java(nested, java)


def verify_forge_login(jar, loader_version, *, alias=False, client="vanilla"):
    """Detect reissued incompatible builds even if the file hash has changed."""
    prefix = "me/lucko/luckperms/forge/"
    with zipfile.ZipFile(io.BytesIO(jar.read("luckperms-forge.jarinjar"))) as inner:
        executor = prefix + "ForgeCommandExecutor.class"
        if numbers(loader_version)[0] == 46 and executor in inner.namelist():
            bytecode = inner.read(executor)
            if b"literal" in bytecode and b"m_82127_" not in bytecode:
                raise ValueError(FORGE_UNMAPPED)
        capability = prefix + "capabilities/UserCapability.class"
        # UserCapability is exported in the outer JAR. The listeners and
        # implementation are in the private loader's nested JAR.
        needs_alias = numbers(loader_version) >= (50,) and any(
            capability in source.namelist() and b"m_339182_" in source.read(capability)
            for source in (jar, inner))
        if alias != needs_alias:
            raise ValueError(FORGE_LOGIN_CRASH)
        plugin = inner.read(prefix + "LPForgePlugin.class")
        messenger = inner.read(prefix + "messaging/PluginMessageMessenger.class")
        required = (b"registerChannel" in plugin and b"luckperms:update" in messenger
                    and b"eventNetworkChannel" in messenger and b"optional" not in messenger)
        if required != (client == "forge-luckperms"):
            raise ValueError("Mandatory Forge luckperms:update channel requires a separate client check")


def verify_neoforge_login(jar, fix=None):
    """Reject another build if the publisher ships the known broken code again."""
    prefix = "me/lucko/luckperms/neoforge/"
    with zipfile.ZipFile(io.BytesIO(jar.read("luckperms-neoforge.jarinjar"))) as inner:
        task = prefix + "util/AsyncConfigurationTask.class"
        if task in inner.namelist() and b"finishCurrentTask" not in inner.read(task) and fix != LOGIN_HANG:
            raise ValueError(LOGIN_HANG)
        affected = [prefix + name + ".class" for name in ("capabilities/UserCapabilityImpl",
                    "context/NeoForgeContextManager", "listeners/NeoForgeConnectionListener")]
        if all(name in inner.namelist() for name in affected):
            fingerprint = hashlib.sha256(b"".join(inner.read(name) for name in affected)).hexdigest()
            if fingerprint == "58b826241405233c1a6255d50bb551061c9900c11e1b1bd2494312f5ba7850e6" and not fix:
                raise ValueError(LOGIN_CRASH)


def verify_command_mixin(mc, jar):
    """Check the descriptors in the actual jar, including builds with a correct refmap but a bad handler."""
    game = numbers(mc)
    mapped = game < (26,)
    mixin = "me/lucko/luckperms/fabric/mixin/" + ("CommandManagerMixin" if mapped else "CommandsMixin")
    if mixin + ".class" not in jar.namelist():
        return  # Older builds such as 5.3.9 have no command hook.
    bytecode = jar.read(mixin + ".class")
    args = "Lnet/minecraft/class_2168;" if game <= (1, 19) else "Lcom/mojang/brigadier/ParseResults;"
    if game >= (26, 4):
        args = "Lnet/minecraft/commands/CommandSourceStack;Lnet/minecraft/commands/ParseBox$Result;"
    args += "Ljava/lang/String;"
    returns = "I" if game < (1, 20, 3) else "V"
    if mapped:
        target = f"method_9249({args}){returns}"
        if "luckperms-refmap.json" in jar.namelist():
            refs = json.loads(jar.read("luckperms-refmap.json"))["mappings"]
            execute = refs[mixin]["execute"]
            if mc == "1.19" and "(Lcom/mojang/brigadier/ParseResults;" in execute:
                raise ValueError(COMMAND_ARGUMENTS)
            if execute != "Lnet/minecraft/class_2170;" + target:
                raise ValueError(f"CommandManagerMixin has incompatible target for {mc}: {execute}")
        elif target.encode() not in bytecode:
            raise ValueError(f"CommandManagerMixin lacks {target} for {mc}")
    handler = f"({args}Lorg/spongepowered/asm/mixin/injection/callback/CallbackInfo"
    if returns == "V" and (handler + "Returnable;)V").encode() in bytecode:
        raise ValueError(COMMAND_CALLBACK)
    expected = handler + ("Returnable" if returns == "I" else "") + ";)V"
    if expected.encode() not in bytecode:
        raise ValueError(f"Incompatible command injection descriptor for {mc}")


def verify(row, item):
    """Download and inspect one requested minimum. Server proof belongs to the smoke tests."""
    path = checked_jar(item)
    verify_api(path)
    with zipfile.ZipFile(path) as jar:
        verify_java(jar, row["java"])
        if platform(row) != "fabric":
            neo = platform(row) == "neoforge"
            if neo:
                fix = NEOFORGE_FIXES.get(numbers(item["version"])) if row["minecraft"] in NEO_LOGIN_HOOKS else None
                verify_neoforge_login(jar, fix)
            else:
                alias = (item["sha1"] in FORGE_SRG_FILES
                         and (1, 21) <= numbers(row["minecraft"]) <= (1, 21, 5))
                verify_forge_login(jar, row["loaderVersion"], alias=alias, client=item.get("client", "vanilla"))
            text = jar.read("META-INF/" + ("neoforge." if neo else "") + "mods.toml").decode()
            minimum = re.search(r'loaderVersion\s*=\s*"\[(\d+),\)"', text)
            fml = 1 if neo else numbers(row["loaderVersion"])[0]
            version = re.search(r'\bversion\s*=\s*"([^"]+)"', text)
            if (not minimum or fml < int(minimum[1]) or not re.search(r'modId\s*=\s*"luckperms"', text)
                    or not version or numbers(version[1]) != numbers(item["version"])):
                raise ValueError(f"Incompatible FML metadata: {path.name}")
            for dep in text.split("[[dependencies.luckperms]]")[1:]:
                if not re.search(r'mandatory\s*=\s*true|type\s*=\s*"required"', dep):
                    continue
                mod = re.search(r'modId\s*=\s*"([^"]+)"', dep)
                bound = re.search(r'versionRange\s*=\s*"\[([\d.]+),\)"', dep)
                if (not mod or mod[1] != platform(row) or not bound
                        or numbers(row["loaderVersion"]) < numbers(bound[1])):
                    raise ValueError(f"Unresolved required dependency in {path.name}")
            return
        verify_command_mixin(row["minecraft"], jar)
        fabric = json.loads(jar.read("fabric.mod.json"))
        if (fabric["id"] != "luckperms" or numbers(fabric["version"]) != numbers(item["version"])
                or not supports(row, fabric["depends"])):
            raise ValueError(f"Incompatible Fabric metadata: {path.name}")
        provided = modules(jar)
        for dependency in item["dependencies"]:
            api = checked_jar(dependency)
            if not supports(row, api_constraints(api)):
                raise ValueError(f"Incompatible API: {api.name}")
            with zipfile.ZipFile(api) as extra:
                provided.update(modules(extra))
        missing = [key for key, constraint in fabric["depends"].items()
                   if key not in ("minecraft", "java", "fabricloader")
                   and (key not in provided or constraint != "*" and not accepts(provided[key], constraint))]
        if missing:
            raise ValueError(f"{row['id']} lacks modules: {sorted(missing)}")


def verify_all(rows, catalog):
    """Fetch each binary once, then check every pairing, including API module providers."""
    cases = [(row, item) for row in rows for item in catalog[row["id"]]]
    files = {file["sha1"]: file for _, item in cases for file in [item, *item.get("dependencies", [])]}
    failures = {}

    def fetch(item):
        try:
            path = checked_jar(item)
            if item["id"] == "luckperms":
                verify_api(path)
        except Exception as exc:
            return item["sha1"], f"{item['filename']}: {exc}"
        return item["sha1"], None

    with ThreadPoolExecutor(max_workers=3) as pool:
        for index, (sha, error) in enumerate(pool.map(fetch, files.values()), start=1):
            if error:
                failures[sha] = error
                print(error, flush=True)
            if index % 10 == 0 or index == len(files):
                print(f"Checked {index}/{len(files)} distinct files", flush=True)
    results = []
    for row, item in cases:
        hashes = [file["sha1"] for file in [item, *item.get("dependencies", [])]]
        record = {"id": row["id"], "version": item["version"], "sha1": hashes[0], "dependencies": hashes[1:]}
        problems = [failures[sha] for sha in hashes if sha in failures]
        if not problems:
            try:
                verify(row, item)
            except Exception as exc:
                problems.append(str(exc))
        record["verified"] = not problems
        if problems:
            record["error"] = "; ".join(problems)
            print(row["id"], item["version"], record["error"], flush=True)
        results.append(record)
    report = REPORT.with_name("luckperms-verification.json")
    report.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    success = sum(r["verified"] for r in results)
    print(f"Verified {success}/{len(results)} LuckPerms combinations, report in {report}")
    return success == len(results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="append", default=[], metavar="ID",
                        help="Also inspect the minimum JAR and dependencies for this target")
    parser.add_argument("--verify-all", action="store_true",
                        help="Check hashes, bytecode, API and declared dependencies for all releases (needs javap)")
    args = parser.parse_args()
    rows = json.loads(matrix.MATRIX.read_bytes())["targets"]
    excluded = []
    result = discover(rows, excluded=excluded)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    REPORT.with_name("luckperms-exclusions.json").write_text(json.dumps(excluded, indent=2) + "\n", encoding="utf-8")
    print(f"{sum(map(bool, result.values()))}/{len(result)} targets with LuckPerms candidates")
    if args.verify_all and not verify_all(rows, result):
        raise SystemExit(1)
    for key in args.verify:
        if not result.get(key):
            parser.error(f"No LuckPerms release for {key}")
        verify(next(r for r in rows if r["id"] == key), result[key][0])
        print(f"Verified {key} {result[key][0]['version']}")


if __name__ == "__main__":
    main()
