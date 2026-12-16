"""Generate loader descriptors and validate mapped artifacts before collection."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import sys
from pathlib import Path
from zipfile import ZipFile

ROOT = "me.vetustus.server.simplechat"
MOD_NAME = "SimpleChat 2"
MIXINS = "simplechat.mixins.json"
LOADER_FILES = {"fabric.mod.json", "quilt.mod.json", "META-INF/mods.toml", "META-INF/neoforge.mods.toml"}
RESOURCES = Path(__file__).resolve().parents[1] / "src/main/resources"
URL = "https://github.com/starkio/SimpleChat"
AUTHORS = ["vetustus", "AzureDoom", "rantuhin", "stark"]
ADAPTERS = {"ftbteams": "FTBTeamsIntegration", "luckperms": "LuckPermsIntegration",
            "placeholder": "PlaceholderIntegration", "vanish": "VanishIntegration"}
VERSION = re.search(r"^mod_version=(\S+)", Path("gradle.properties").read_text(), re.M)[1]


def descriptors(row):
    mc, loader, minimum = row["minecraft"], row["loader"], row["loaderVersion"]
    version = tuple(map(int, mc.split(".")))
    java = row["java"]
    neo = loader == "neoforge" and version >= (1, 20, 5)
    srg = loader == "forge" or loader == "neoforge" and mc == "1.20.1"
    # Forge 50 uses upstream Mixin 0.8.5, whose enum predates JAVA_21.
    # This is the required Mixin feature level, not the game's JVM target.
    mixin_level = 17 if loader == "forge" and mc == "1.20.6" else min(java, 21)
    config = dict(required=True, minVersion="0.8", package=ROOT + ".mixin",
                  compatibilityLevel=f"JAVA_{mixin_level}",
                  mixins=["CommandsMixin", "PlayerListMixin"], injectors={"defaultRequire": 1})
    if loader == "forge" and mc == "1.21.9" and minimum == "59.0.5":
        config["server"] = ["ForgeConfigShutdownMixin"]
    if loader == "forge" and mc == "1.21" and minimum == "51.0.33":
        config["server"] = ["ForgeWatcherShutdownMixin"]
    if loader == "forge" and mc == "1.19" and row.get("integrations", {}).get("luckperms"):
        config["mixins"].append("ForgePlayerEventMixin")
        config["plugin"] = ROOT + ".compat.ForgePlayerEventPlugin"
    if loader == "forge" and (1, 21) <= version <= (1, 21, 5) and row.get("integrations", {}).get("luckperms"):
        config["mixins"].append("ForgeLuckPermsMixin")
        config["plugin"] = ROOT + ".compat.ForgeLuckPermsPlugin"
    if loader in ("fabric", "quilt") and mc == "1.20.2" and row.get("integrations", {}).get("ftbteams"):
        config["mixins"].extend(["Ftb1202AdvancementsMixin", "Ftb1202TeamNbtMixin", "Ftb1202PlayerNbtMixin"])
        config["plugin"] = ROOT + ".compat.Ftb1202Plugin"
    if loader in ("fabric", "quilt") and mc == "1.20.5" and row.get("integrations", {}).get("ftbteams"):
        config.setdefault("server", []).extend(["Ftb1205PacketMixin", "Ftb1205TeamMessageMixin"])
        config["plugin"] = ROOT + ".compat.Ftb1205Plugin"
    if loader in ("fabric", "quilt") and mc == "1.21.2" and row.get("integrations", {}).get("ftbteams"):
        config.setdefault("server", []).extend([
            "Ftb1212IconsMixin", "Ftb1212ArgumentsMixin", "Ftb1212CommandWireMixin",
            "Ftb1212CommandSourceMixin", "Ftb1212CloneMixin", "Ftb1212PermissionsMixin",
        ])
        config["plugin"] = ROOT + ".compat.Ftb1212Plugin"
    if loader in ("fabric", "quilt", "neoforge") and mc == "26.3" and row.get("integrations", {}).get("ftbteams"):
        config.setdefault("server", []).extend(
            ["Ftb263CommandWireMixin", "Ftb263LibraryItemsMixin", "Ftb263AdvancementsMixin"])
        if loader == "neoforge":
            config["server"].extend(["Ftb263NeoArgumentsMixin", "Ftb263NeoPayloadMixin", "Ftb263NeoPacketMixin"])
        else:
            config["server"].append("Ftb263ArgumentsMixin")
        config["plugin"] = ROOT + ".compat.Ftb263Plugin"
    if loader in ("fabric", "neoforge") and mc == "26.4" and row.get("integrations", {}).get("ftbteams"):
        config.setdefault("server", []).extend([
            "Ftb263LibraryItemsMixin", "Ftb263AdvancementsMixin",
            "Ftb264AbiMixin", "Ftb264ArgumentsMixin", "Ftb264CommandWireMixin", "Ftb264DispatcherAccessor",
            "Ftb264ParseContextMixin", "Ftb264ParseSourceMixin", "Ftb264PermissionsMixin",
            "Ftb264ScoreboardColorMixin", "Ftb264SuggestionSourceMixin", "Ftb264TeamCommandMixin",
            "Ftb264TeamSuggestionMixin",
        ])
        if loader == "fabric":
            config["server"].extend(["Ftb264FabricEntrypointMixin", "Ftb264FabricParseContextMixin"])
        else:
            config["server"].extend([
                "Ftb264NeoEntrypointMixin", "Ftb264NeoMiscMixin", "Ftb263NeoPayloadMixin", "Ftb263NeoPacketMixin",
            ])
            if minimum in ("26.4.0.33-beta", "26.4.0.34-beta"):
                config["server"].append("Neo264NetworkFiltersMixin")
        config["plugin"] = ROOT + ".compat.Ftb264Plugin"
    if loader == "neoforge" and mc in ("1.20.5", "1.20.6") and row.get("integrations", {}).get("luckperms"):
        config["mixins"].append("NeoResourceLocationMixin")
        config["plugin"] = ROOT + ".compat.NeoResourceLocationPlugin"
    if loader == "neoforge" and (1, 21) <= version <= (1, 21, 3) and row.get("integrations", {}).get("luckperms"):
        config["mixins"].extend(["NeoLuckPermsTaskMixin", "NeoLuckPermsPlayerMixin", "NeoLuckPermsCapabilityMixin"])
        config["plugin"] = ROOT + ".compat.NeoLuckPermsPlugin"
    if loader == "neoforge" and mc in ("1.21.9", "1.21.10", "1.21.11", "26.1", "26.1.1", "26.1.2") and row.get("integrations", {}).get("luckperms"):
        config["mixins"].append("NeoLuckPermsLoginMixin")
        config["plugin"] = ROOT + ".compat.NeoLuckPermsLoginPlugin"
    if mc == "1.21.5" and row.get("integrations", {}).get("luckperms"):
        config["mixins"].append("EarlyConfigMixin")
    if loader in ("fabric", "quilt") and (1, 19, 1) <= version <= (1, 19, 3) and row.get("integrations", {}).get("luckperms"):
        config["mixins"].append("OfflineProfileMixin")
    if srg and java < 21:
        config["refmap"] = "simplechat.refmap.json"
    output = {MIXINS: json.dumps(config, indent=2)}
    integrations = row.get("integrations", {})
    output["simplechat.integrations.json"] = json.dumps(
        {key: integrations[key] for key in ADAPTERS if integrations.get(key)}, indent=2)
    description = "Configurable local, world and global server chat"
    icon = "assets/simplechat/icon.png"
    contact = {"sources": URL, "issues": URL + "/issues"}
    if loader == "fabric":
        output["fabric.mod.json"] = json.dumps(dict(
            schemaVersion=1, id="simplechat", name=MOD_NAME, version=VERSION,
            description=description, icon=icon, environment="*", license="MIT",
            authors=AUTHORS, contact=contact, mixins=[MIXINS],
            entrypoints={"main": [ROOT + ".platform.Entrypoint"]},
            depends={"minecraft": "=" + mc, "fabricloader": ">=" + minimum, "java": f">={java}"}
        ), indent=2)
    elif loader == "quilt":
        output["quilt.mod.json"] = json.dumps({
            "schema_version": 1, "mixin": MIXINS,
            "quilt_loader": {
                "group": "me.vetustus.server", "id": "simplechat", "version": VERSION,
                "metadata": {"name": MOD_NAME, "description": description, "icon": icon,
                             "contributors": {a: "Developer" for a in AUTHORS}, "license": "MIT",
                             "contact": contact},
                "intermediate_mappings": "net.fabricmc:intermediary",
                "depends": [{"id": "minecraft", "versions": "=" + mc},
                            {"id": "quilt_loader", "versions": ">=" + minimum},
                            {"id": "java", "versions": f">={java}"}]
            }
        }, indent=2)
    else:
        name = "META-INF/neoforge.mods.toml" if neo else "META-INF/mods.toml"
        fml = "1" if loader == "neoforge" and not srg else minimum.split(".")[0]
        contents = f"""modLoader="javafml"
loaderVersion="[{fml},)"
license="MIT"
issueTrackerURL="{URL}/issues"

[[mods]]
modId="simplechat"
version="{VERSION}"
displayName="{MOD_NAME}"
displayURL="{URL}"
logoFile="{icon}"
authors="{', '.join(AUTHORS)}"
description="{description}"
displayTest="IGNORE_ALL_VERSION"
"""
        for dep, vrange in (("minecraft", f"[{mc}]"), ("forge" if srg else "neoforge", f"[{minimum},)")):
            required = 'type="required"' if neo else 'mandatory=true'
            contents += f"""
[[dependencies.simplechat]]
modId="{dep}"
{required}
versionRange="{vrange}"
ordering="NONE"
side="BOTH"
"""
        if not srg:
            contents += f'\n[[mixins]]\nconfig="{MIXINS}"\n'
        output[name] = contents
        # Before 1.18 Forge requires explicit metadata even for an empty data pack.
        if loader == "forge" and version < (1, 18):
            output["pack.mcmeta"] = json.dumps({
                "pack": {"description": MOD_NAME, "pack_format": 6 if version < (1, 17) else 7}
            }, indent=2)
    return output


def verify(row, path):
    with ZipFile(path) as jar:
        names = jar.namelist()
        if jar.testzip() or len(set(names)) != len(names) or any(n.endswith((".java", ".jar")) for n in names):
            raise ValueError("Malformed archive or embedded sources/dependencies")
        manifest = descriptors(row)
        if LOADER_FILES.intersection(names) != LOADER_FILES.intersection(manifest):
            raise ValueError(f"Unexpected loader descriptors for {row['id']}")
        for resource in ("LICENSE", "LICENSE-stonecutter-template", "assets/simplechat/icon.png"):
            if resource not in names or jar.getinfo(resource).file_size == 0:
                raise ValueError("Missing release resource " + resource)
        for resource, expected in manifest.items():
            if resource not in names:
                raise ValueError("Missing descriptor " + resource)
            actual = jar.read(resource).decode("utf-8")
            if resource.endswith(".json"):
                equal = json.loads(actual) == json.loads(expected)
            else:
                equal = actual.replace("\r\n", "\n").strip() == expected.strip()
            if not equal:
                raise ValueError(f"Metadata mismatch for {row['id']}: {resource}")
        config = json.loads(jar.read(MIXINS))
        if json.loads(jar.read("simplechat.json")) != json.loads((RESOURCES / "simplechat.json").read_bytes()):
            raise ValueError("Incorrect default configuration")
        if "refmap" in config and not json.loads(jar.read(config["refmap"])).get("mappings"):
            raise ValueError("No mixin mappings")
        root = ROOT.replace(".", "/") + "/"
        if "integrations" in row:
            references = jar.read(root + "integration/Integrations.class") + jar.read(root + "integration/IntegrationSupport.class")
            for key, adapter in ADAPTERS.items():
                enabled = bool(row["integrations"].get(key))
                present = root + "integration/" + adapter + ".class" in names
                if enabled != present or enabled != (adapter.encode() in references):
                    raise ValueError(f"Incorrect optional adapter for {row['id']}: {adapter}")
            if row["integrations"].get("placeholder"):
                mod_id = b"placeholder_api_neoforge" if row["loader"] == "neoforge" else b"placeholder-api"
                for owner in ("IntegrationSupport", "Integrations$Lookup"):
                    if mod_id not in jar.read(root + "integration/" + owner + ".class"):
                        raise ValueError(f"Incorrect Placeholder API id for {row['id']} in {owner}")
        required = ["SimpleChat", "platform/Entrypoint", "api/event/PlayerChatCallback", "api/Placeholders",
                    "chat/ChatRouter", "formatting/ChatFormatter", "config/ConfigStore",
                    *("mixin/" + m for m in config["mixins"] + config.get("server", []))]
        if "plugin" in config:
            required.append(config["plugin"].removeprefix(ROOT + ".").replace(".", "/"))
        for clazz in required:
            if root + clazz + ".class" not in names:
                raise ValueError("Missing mod class " + clazz)
        for name in names:
            if name.endswith(".class"):
                code = jar.read(name)
                if not name.startswith(root) or code[:4] != b"\xca\xfe\xba\xbe":
                    raise ValueError("Unexpected class in release " + name)
                if int.from_bytes(code[6:8], "big") != 44 + row["java"]:
                    raise ValueError("Unexpected class version " + name)
        hook = jar.read(root + "mixin/PlayerListMixin.class")
        if row["mappings"] == "mojang" and row["loader"] in ("fabric", "quilt"):
            if b"net/minecraft/class_" not in hook:
                raise ValueError("Development mappings in remapped jar")


def collect(row, path):
    verify(row, path)
    key = row["id"]
    out = Path("dist") / f"simplechat-{VERSION}-mc{key}.jar"
    out.parent.mkdir(exist_ok=True)
    shutil.copyfile(path, out)
    report = Path(f"build/reports/compatibility/{key}.json")
    report.parent.mkdir(parents=True, exist_ok=True)
    result = {"id": key, "build": True, "sha256": hashlib.sha256(out.read_bytes()).hexdigest()}
    if report.exists():
        previous = json.loads(report.read_bytes())
        if previous.get("sha256") == result["sha256"]:
            result = {**previous, **result}
    report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {out}")


if __name__ == "__main__":
    mode, target, destination = sys.argv[1:]
    row = next(t for t in json.loads(Path("versions/matrix.json").read_bytes())["targets"] if t["id"] == target)
    if mode == "generate":
        for filename, content in descriptors(row).items():
            file = Path(destination, filename)
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(content + "\n", encoding="utf-8")
    elif mode == "collect":
        collect(row, Path(destination))
    else:
        raise SystemExit("Expected generate or collect")
