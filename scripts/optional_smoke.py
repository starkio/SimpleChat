#!/usr/bin/env python3
"""Verify real PB4 placeholders on a disposable Fabric 1.20.1 server."""

import contextlib
import hashlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

import integration_catalog
import matrix
import release
import smoke

TARGET = "1.20.1-fabric"
VERSION = "2.1.3+1.20.1"
PB4 = f"placeholder-api-{VERSION}.jar"
URL = f"https://maven.nucleoid.xyz/eu/pb4/placeholder-api/{VERSION}/{PB4}"
SHA256 = "50be3465524428918c1bc7747e8e5e8364937752aa29126a2b28100db93e8542"


def check_placeholders(server, protocol):
    profile = server.directory / "config/simplechat.json"
    config = json.loads(profile.read_bytes())
    template = "[%server:online%|%server:mod_version placeholder-api%] %player:name%: %message%"
    config.update(local_chat_format=template, global_chat_format=template)
    profile.write_text(json.dumps(config), encoding="utf-8")
    server.command("simplechat", "Settings are reloaded!")
    with contextlib.ExitStack() as clients:
        a = clients.enter_context(contextlib.closing(smoke.Client(server.port, smoke.PLAYERS[0], protocol)))
        a.chat("Solo")
        a.expect(f"[1|{VERSION}] {a.name}: Solo")
        b = clients.enter_context(contextlib.closing(smoke.Client(server.port, smoke.PLAYERS[1], protocol)))
        message = "Привет %player:name% %server:online%"
        b.chat("!" + message)
        for client in (a, b):
            client.expect(f"[2|{VERSION}] {b.name}: {message}")


def main():
    if os.getenv("MINECRAFT_EULA") != "true":
        raise SystemExit("Set MINECRAFT_EULA=true only after accepting https://www.minecraft.net/eula")
    os.chdir(matrix.ROOT)
    data = json.loads(matrix.MATRIX.read_bytes())
    row = release.targets(data)[TARGET]
    jar = release.jar_for(TARGET, release.version())
    release.artifact_validator()(row, jar)
    smoke.WORK = matrix.ROOT / "build/optional"
    smoke.WORK.mkdir(parents=True, exist_ok=True)
    command, protocol = smoke.launcher(row, data["releases"][row["minecraft"]])
    # Reuse the catalog's pinned copy when the normal integration suite has already fetched it.
    pinned = next(iter(integration_catalog.select(
        integration_catalog.profiles(data, row, "placeholder"), VERSION)), None)
    cached = integration_catalog.CACHE / pinned["sha1"] / pinned["filename"] if pinned else None
    pb4 = cached.read_bytes() if cached and cached.is_file() else matrix.download(pinned["url"] if pinned else URL)
    if hashlib.sha256(pb4).hexdigest() != SHA256:
        raise ValueError(f"SHA-256 mismatch: {PB4}")
    with tempfile.TemporaryDirectory(dir=smoke.WORK, prefix="pb4-") as tmp:
        directory = Path(tmp)
        mods = directory / "mods"
        mods.mkdir()
        shutil.copyfile(jar, mods / jar.name)
        (mods / PB4).write_bytes(pb4)
        server = smoke.Server(directory, command, flat=True)
        try:
            server.wait("Done (", timeout=360)
            server.wait(f"{smoke.HOST}:{server.port}")
            server.wait("SimpleChat initialized")
            server.wait("placeholder-api " + VERSION)
            check_placeholders(server, protocol)
        finally:
            try:
                server.close()
            finally:
                (smoke.WORK / "pb4.log").write_text("".join(server.output), encoding="utf-8")
    print(f"PASS {TARGET} with {PB4}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
