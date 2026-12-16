"""Provision a dedicated Forge or NeoForge server from a pinned official installer."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import zipfile

import matrix

REPOSITORIES = {"net.minecraftforge": "https://maven.minecraftforge.net",
                "net.neoforged": "https://maven.neoforged.net/releases"}


def installer(row, cache):
    group, artifact, version = row["artifact"].split(":")
    if group not in REPOSITORIES or artifact not in ("forge", "neoforge") or not re.fullmatch(r"[\w.+-]+", version):
        raise ValueError(f"Invalid Forge coordinate for {row['id']}")
    name = f"{artifact}-{version}-installer.jar"
    url = f"{REPOSITORIES[group]}/{group.replace('.', '/')}/{artifact}/{version}/{name}"
    path = cache / group / name
    digest = matrix.download(url + ".sha1").decode("ascii").split()[0].lower()
    if not re.fullmatch("[a-f0-9]{40}", digest):
        raise ValueError(f"Invalid Maven checksum for {name}")
    if not path.is_file() or hashlib.sha1(path.read_bytes()).hexdigest() != digest:
        raw = matrix.download(url)
        if hashlib.sha1(raw).hexdigest() != digest:
            raise ValueError(f"Checksum mismatch for {name}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    return path


def seed_libraries(profile, directory):
    """Use only Gradle files matching the installer's own artifact digest."""
    home = Path(os.environ.get("GRADLE_USER_HOME") or Path.home() / ".gradle")
    cache = home / "caches/modules-2/files-2.1"
    for lib in profile.get("libraries", []):
        artifact = lib.get("downloads", {}).get("artifact", {})
        digest = artifact.get("sha1", "")
        parts = lib["name"].split("@", 1)[0].split(":")
        if len(parts) < 3 or not re.fullmatch("[0-9a-f]{40}", digest):
            continue
        group, name, version = parts[:3]
        filename = artifact.get("path", "").split("/")[-1]
        if not all(re.fullmatch(r"[\w-][\w.+-]*", item) for item in (group, name, version, filename)):
            continue
        relative = Path(*group.split("."), name, version, filename)
        if relative.as_posix() != artifact["path"]:
            continue
        dest = directory / "libraries" / relative
        if dest.exists():
            continue
        # Gradle may render a SHA-1 as a hexadecimal integer without leading zeroes.
        for source in (cache / group / name / version / digest / filename,
                       cache / group / name / version / (digest.lstrip("0") or "0") / filename,
                       matrix.ROOT / ".gradle/neoformruntime/artifacts" / relative,
                       home / "caches/neoformruntime/artifacts" / relative):
            if source.is_file() and hashlib.sha1(source.read_bytes()).hexdigest() == digest:
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, dest)
                break


def prepare(row, vanilla, work, directory):
    """The installer owns its temporary server tree. No generated shell scripts are executed."""
    mc = row["minecraft"]
    key = row["id"]
    path = installer(row, work / "installers")
    with zipfile.ZipFile(path) as archive:
        profile = json.loads(archive.read("install_profile.json"))
        if profile.get("minecraft") != mc:
            raise ValueError(f"Unexpected installer target for {key}")
        if "version.json" in archive.namelist():
            seed_libraries(json.loads(archive.read("version.json")), directory)
    seed_libraries(profile, directory)
    game = directory / f"minecraft_server.{mc}.jar"
    if mc != "1.16.5":
        game = directory / f"libraries/net/minecraft/server/{mc}/server-{mc}.jar"
    game.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(vanilla, game)
    log = work / f"{key}-install.log"
    print(f"Installing {key} using {path.name}", flush=True)
    with log.open("wb") as output:
        proc = subprocess.run(["java", "-Xmx1G", "-Djava.awt.headless=true", "-jar", str(path), "--installServer"],
                              cwd=directory, stdout=output, stderr=subprocess.STDOUT, timeout=1200)
    if proc.returncode:
        raise RuntimeError(f"{key}: installer exited with {proc.returncode}. See {log.name}")
    command = ["java", "-Xms512M", "-Xmx2G", "-Dfile.encoding=UTF-8"]
    if mc == "1.16.5":
        entry = directory / f"forge-{row['artifact'].split(':')[-1]}.jar"
        if not entry.is_file():
            raise FileNotFoundError(entry)
        return command + ["-jar", entry.name, "nogui"]
    filename = "win_args.txt" if os.name == "nt" else "unix_args.txt"
    args = list((directory / "libraries/net").glob(f"*/*/*/{filename}"))
    if not args and profile.get("path") == row["artifact"] + ":shim":
        # Some installers ship an executable shim instead of JVM argument files.
        return command + ["-jar", install_shim(row, path, directory), "nogui"]
    if len(args) != 1:
        raise RuntimeError(f"Expected exactly one {filename} after installation, see {log.name}")
    return command + ["@" + str(args[0].relative_to(directory)), "nogui"]


def install_shim(row, installer_path, directory):
    """Use only the exact entry embedded in the checksum-verified installer."""
    group, artifact, version = row["artifact"].split(":")
    filename = f"{artifact}-{version}-shim.jar"
    with zipfile.ZipFile(installer_path) as archive:
        contents = archive.read(f"maven/{group.replace('.', '/')}/{artifact}/{version}/{filename}")
    path = directory / filename
    if path.exists():
        if path.read_bytes() != contents:
            raise ValueError(f"Unexpected installed shim: {filename}")
    else:
        with path.open("xb") as output:
            output.write(contents)
    return filename
