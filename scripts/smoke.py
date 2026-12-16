#!/usr/bin/env python3
"""Run one release JAR on a disposable, loopback-only dedicated server."""

import argparse
import contextlib
import hashlib
import io
import json
import os
import re
import secrets
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import uuid
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple

import matrix
import release

HOST = "127.0.0.1"
PLAYERS = ("ChatAlpha", "ChatBeta")
WORK = matrix.ROOT / "build/smoke"
MAVEN = {"https://maven.fabricmc.net/", "https://maven.quiltmc.org/repository/release/"}


def verify(raw, expected, name):
    if hashlib.sha1(raw).hexdigest() != expected.lower():
        raise ValueError(f"SHA-1 mismatch: {name}")
    return raw


def minecraft_server(row, manifest):
    mc = row["minecraft"]
    gradle = Path(os.getenv("GRADLE_USER_HOME", Path.home() / ".gradle"))
    local = WORK / f"minecraft-{mc}.json"
    for path in (local, matrix.ROOT / f".gradle/neoformruntime/artifacts/minecraft_{mc}_version_manifest.json",
                 gradle / f"caches/neoformruntime/artifacts/minecraft_{mc}_version_manifest.json",
                 gradle / "caches/fabric-loom" / mc / "mojang_minecraft_info.json"):
        if path.is_file():
            data = path.read_bytes()
            if hashlib.sha1(data).hexdigest() == manifest["sha1"]:
                break
    else:
        data = verify(matrix.download(manifest["url"]), manifest["sha1"], mc)
        local.write_bytes(data)
    server = json.loads(data)["downloads"]["server"]
    if not server["url"].startswith("https://piston-data.mojang.com/"):
        raise ValueError(f"Unexpected Minecraft download URL: {server['url']}")
    cache = WORK / f"minecraft-{mc}.jar"
    for path in (cache, gradle / "caches/fabric-loom" / mc / "minecraft-server.jar"):
        if path.is_file() and hashlib.sha1(path.read_bytes()).hexdigest() == server["sha1"]:
            return path
    cache.write_bytes(verify(matrix.download(server["url"]), server["sha1"], mc))
    return cache


def library(item):
    base = item["url"]
    group, artifact, version = item["name"].split(":")
    if base not in MAVEN or not all(re.fullmatch(r"[\w-][\w.+-]*", part) for part in (group, artifact, version)):
        raise ValueError(f"Unexpected loader library: {item['name']}")
    filename = f"{artifact}-{version}.jar"
    url = f"{base}{group.replace('.', '/')}/{artifact}/{version}/{filename}"
    digest = item.get("sha1") or matrix.download(url + ".sha1").decode("ascii").split()[0]
    if not re.fullmatch("[a-fA-F0-9]{40}", digest):
        raise ValueError(f"Invalid Maven hash for {filename}")
    dest = WORK / "libraries" / digest / filename
    if not dest.exists() or hashlib.sha1(dest.read_bytes()).hexdigest() != digest.lower():
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(verify(matrix.download(url), digest, filename))
    return str(dest)


def launcher(row, manifest):
    loader = row["loader"]
    profile = matrix.server_profile(row)
    WORK.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=5) as pool:
        server = pool.submit(minecraft_server, row, manifest)
        paths = list(pool.map(library, profile["libraries"]))
        vanilla = server.result()
    options = []
    with zipfile.ZipFile(vanilla) as archive:
        version = json.loads(archive.read("version.json"))
        protocol = version.get("protocol_version")
        if "loaderLibrariesFrom" in row and version.get("id") != row["minecraft"]:
            raise ValueError(f"Unexpected Mojang game for the direct Quilt launcher: {vanilla}")
        if loader == "quilt" and "org/apache/logging/log4j/Logger.class" in archive.namelist():
            # Pre-1.18 server JARs bundle Log4j. Let Quilt load it once via Knot,
            # otherwise Logger and Supplier can come from different class loaders.
            options.append(f"-Dloader.gameJarPath.server={vanilla}")
        else:
            paths.append(str(vanilla))
    print(f"Resolved {row['id']} {row['loaderVersion']}", flush=True)
    return ["java", "-Xms512M", "-Xmx2048M", "-Dfile.encoding=UTF-8",
            *options, "-cp", os.pathsep.join(paths), profile["mainClass"], "nogui"], protocol


def wait_until(predicate, description, timeout=10):
    end = time.monotonic() + timeout
    while not predicate():
        if time.monotonic() > end:
            raise TimeoutError(description)
        time.sleep(0.08)


def offline_uuid(name):
    # Matching UUIDUtil.createOfflinePlayerUUID, unrelated to authentication.
    digest = hashlib.md5(f"OfflinePlayer:{name}".encode(), usedforsecurity=False).digest()
    return uuid.UUID(bytes=digest, version=3)


class Server:
    def __init__(self, directory, command, flat=False):
        self.directory = directory
        # Between this probe and Minecraft's bind the JVM downloads libraries.
        # Keep the listener outside the OS ephemeral range used by those requests.
        with socket.socket() as sock:
            for _ in range(32):
                self.port = 20000 + secrets.randbelow(12000)
                try:
                    sock.bind((HOST, self.port))
                    break
                except OSError:
                    continue
            else:
                raise RuntimeError("No free local server port")
        (directory / "eula.txt").write_text("eula=true\n", encoding="ascii")
        # Modern dedicated servers enable the whitelist by default.
        players = [{"name": name, "uuid": str(offline_uuid(name))} for name in PLAYERS]
        (directory / "whitelist.json").write_text(json.dumps(players), encoding="ascii")
        world = ""
        if flat:
            # 1.18 requires the nested structures map. Newer codecs ignore it.
            world = ('level-type=flat\ngenerator-settings={"biome":"minecraft:plains",'
                     '"structures":{"structures":{}},"layers":[{"block":"minecraft:stone","height":4}]}\n')
        (directory / "server.properties").write_text(
            f"server-ip={HOST}\nserver-port={self.port}\n"
            "online-mode=false\nenforce-secure-profile=false\nenable-rcon=false\nenable-query=false\n"
            "network-compression-threshold=-1\nview-distance=3\nsimulation-distance=3\n"
            "gamemode=creative\ndifficulty=peaceful\ngenerate-structures=false\nspawn-protection=0\n"
            + world, encoding="ascii")
        self.output = []
        self.boot_failure = None
        self.proc = subprocess.Popen(command, cwd=directory, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
        self.reader = threading.Thread(target=self.read_log, daemon=True)
        self.reader.start()

    def read_log(self):
        for line in self.proc.stdout:
            self.output.append(line)
            if self.boot_failure is None and any(marker in line for marker in (
                    "Caused by: org.spongepowered.asm.mixin.throwables.MixinApplyError:",
                    "Caused by: org.spongepowered.asm.mixin.injection.throwables.InvalidInjectionException:",
                    'Exception in thread "main" java.lang.RuntimeException: java.lang.reflect.InvocationTargetException',
                    "Failed to start the minecraft server")):
                self.boot_failure = line.strip()[:300]
            if any(value in line.lower() for value in ("simplechat", "error", "exception", "reloaded!", "done (")):
                print(line.rstrip(), flush=True)

    def wait(self, text, since=0, timeout=30):
        def ready():
            if text == "Done (" and self.boot_failure:
                raise RuntimeError(f"Server failed during startup: {self.boot_failure}")
            if self.proc.poll() is not None:
                raise RuntimeError(f"Server exited with {self.proc.returncode} before {text}")
            return any(text in line for line in self.output[since:])
        wait_until(ready, f"Server did not print {text}", timeout)

    def command(self, cmd, expected=None):
        since = len(self.output)
        self.proc.stdin.write(cmd + "\n")
        self.proc.stdin.flush()
        if expected:
            self.wait(expected, since)

    def close(self):
        # A loader can fail before reading stdin but keep a non-daemon thread alive.
        # Preserve the first error instead of replacing it with a secondary pipe error.
        failed = sys.exc_info()[0] is not None
        try:
            if self.proc.poll() is None:
                self.command("stop")
            if self.proc.wait(timeout=10 if self.boot_failure else 150) != 0 and not failed:
                raise RuntimeError(f"Server exit code {self.proc.returncode}")
        except (OSError, subprocess.TimeoutExpired):
            if not failed:
                raise
        finally:
            if self.proc.poll() is None:
                self.proc.kill()
                self.proc.wait()
            self.reader.join(timeout=5)
            with contextlib.suppress(OSError):
                self.proc.stdin.close()
            self.proc.stdout.close()


# Vanilla ConnectionProtocol / GameProtocols registrations, checked against the official server
# JARs and https://github.com/PrismarineJS/minecraft-data/tree/master/data/pc
# The clients connect directly to the private server with compression disabled.
class PacketIds(NamedTuple):
    keepalive: int
    reply: int
    position: int
    disconnect: int
    receive_chat: int
    send_chat: int
    loaded: int | None = None


LEGACY = PacketIds(0x21, 0x0F, 0x38, 0x1A, 0x0F, 0x03)
CHAT_PROTOCOLS = {
    754: PacketIds(0x1F, 0x10, 0x34, 0x19, 0x0E, 0x03),  # 1.16.5
    755: LEGACY, 756: LEGACY, 757: LEGACY, 758: LEGACY,  # 1.17–1.18.2
    759: PacketIds(0x1E, 0x11, 0x36, 0x17, 0x5F, 0x04),  # 1.19
    760: PacketIds(0x20, 0x12, 0x39, 0x19, 0x62, 0x05),  # 1.19.1–1.19.2
    761: PacketIds(0x1F, 0x11, 0x38, 0x17, 0x60, 0x05),  # 1.19.3
    762: PacketIds(0x23, 0x12, 0x3C, 0x1A, 0x64, 0x05),  # 1.19.4
    763: PacketIds(0x23, 0x12, 0x3C, 0x1A, 0x64, 0x05),  # 1.20–1.20.1
    764: PacketIds(0x24, 0x14, 0x3E, 0x1B, 0x67, 0x05),  # 1.20.2
    765: PacketIds(0x24, 0x15, 0x3E, 0x1B, 0x69, 0x05),  # 1.20.3–1.20.4
    766: PacketIds(0x26, 0x18, 0x40, 0x1D, 0x6C, 0x06),  # 1.20.5–1.20.6
    767: PacketIds(0x26, 0x18, 0x40, 0x1D, 0x6C, 0x06),  # 1.21–1.21.1
    768: PacketIds(0x27, 0x1A, 0x42, 0x1D, 0x73, 0x07),  # 1.21.2–1.21.3
    769: PacketIds(0x27, 0x1A, 0x42, 0x1D, 0x73, 0x07, 0x2A),  # 1.21.4
    770: PacketIds(0x26, 0x1A, 0x41, 0x1C, 0x72, 0x07, 0x2A),  # 1.21.5
    771: PacketIds(0x26, 0x1B, 0x41, 0x1C, 0x72, 0x08, 0x2B),  # 1.21.6
    772: PacketIds(0x26, 0x1B, 0x41, 0x1C, 0x72, 0x08, 0x2B),  # 1.21.7–1.21.8
    773: PacketIds(0x2B, 0x1B, 0x46, 0x20, 0x77, 0x08, 0x2B),  # 1.21.9–1.21.10
    774: PacketIds(0x2B, 0x1B, 0x46, 0x20, 0x77, 0x08, 0x2B),  # 1.21.11
    775: PacketIds(0x2C, 0x1C, 0x48, 0x20, 0x79, 0x09, 0x2C),  # 26.1–26.1.2
    776: PacketIds(0x2C, 0x1C, 0x48, 0x20, 0x79, 0x09, 0x2C),  # 26.2
    777: PacketIds(0x2D, 0x1C, 0x49, 0x20, 0x7C, 0x09, 0x2C),  # 26.3
    778: PacketIds(0x2E, 0x1C, 0x4A, 0x21, 0x7D, 0x09, 0x2C),  # 26.4
}


def varint(n):
    parts = bytearray()
    while n >= 128:
        parts.append(128 | (n & 127))
        n >>= 7
    return bytes(parts) + bytes([n])


def string(value):
    raw = value.encode("utf-8")
    return varint(len(raw)) + raw


def read_varint(stream):
    value = 0
    for i in range(5):
        raw = stream.read(1)
        if not raw:
            raise EOFError("Connection closed")
        value |= (raw[0] & 127) << (7 * i)
        if raw[0] < 128:
            return value
    raise ValueError("Invalid VarInt")


def read_string(stream):
    return stream.read(read_varint(stream)).decode("utf-8")


def read_nbt(stream, tag=None):
    """Decode unnamed network NBT for system chat, including nested styled components."""
    if tag is None:
        tag = stream.read(1)[0]
    if 1 <= tag <= 6:
        fmt = ">" + "bhiqfd"[tag - 1]
        return struct.unpack(fmt, stream.read(struct.calcsize(fmt)))[0]
    if tag == 8:
        size, = struct.unpack(">H", stream.read(2))
        # Java DataInput.readUTF uses modified UTF-8, including surrogate pairs.
        text = stream.read(size).replace(b"\xc0\x80", b"\0").decode("utf-8", "surrogatepass")
        return text.encode("utf-16", "surrogatepass").decode("utf-16")
    if tag == 10:
        fields = {}
        while child := stream.read(1)[0]:
            name = read_nbt(stream, 8)
            fields[name] = read_nbt(stream, child)
        return fields
    if tag in (7, 9, 11, 12):
        child = stream.read(1)[0] if tag == 9 else {7: 1, 11: 3, 12: 4}[tag]
        count, = struct.unpack(">i", stream.read(4))
        return [read_nbt(stream, child) for _ in range(count)]
    raise ValueError(f"Unsupported NBT tag {tag}")


def plain_text(component):
    if isinstance(component, str):
        return component
    if isinstance(component, list):
        return "".join(map(plain_text, component))
    # NBT wraps primitive entries of a heterogeneous list in an unnamed tag.
    if set(component) == {""}:
        return plain_text(component[""])
    return component.get("text", "") + plain_text(component.get("extra", []))


def check_style(component, name, message):
    """Validate both legacy JSON and modern NBT component styles."""
    clicks, colors = [], []
    pending = [component]
    while pending:
        part = pending.pop()
        if isinstance(part, list):
            pending.extend(part)
        elif isinstance(part, dict):
            if "" in part:
                pending.append(part[""])
            pending.extend(part.get("extra", []))
            click = part.get("click_event") or part.get("clickEvent")
            if click:
                clicks.append((plain_text(part), click.get("action"), click.get("command", click.get("value"))))
            if message in part.get("text", ""):
                colors.append(part.get("color", "").lower())
    if clicks != [(name, "suggest_command", f"/msg {name} ")]:
        raise AssertionError(f"Incorrect nickname click target: {clicks}")
    if colors not in (["gray"], ["#aaaaaa"]):
        raise AssertionError(f"Chat text did not retain the template color: {colors}")


class FabricRegistrySync:
    """Configuration channels used by FTB Teams on Fabric and Quilt, 1.21.11 through 26.2."""

    CHANNEL = "fabric:registry/sync"
    COMPLETE = "fabric:registry/sync/complete"
    REQUIRED = {
        "minecraft:command_argument_type": ("ftbteams:team", "ftbteams:team_property"),
        "minecraft:item": ("ftblibrary:icon_item",),
    }

    def __init__(self):
        self.registered = False
        self.registries = {}

    @staticmethod
    def decode(data):
        # Fabric RegistrySyncPayload groups registries and their entries by
        # namespace. Each run of consecutive IDs starts with a signed delta
        # from the previous run's last ID, even across entry namespaces.
        def identifier_part(namespace=False):
            size = read_varint(data)
            raw = data.read(size)
            if len(raw) != size:
                raise EOFError("Truncated Fabric registry identifier")
            if namespace and not raw:
                return "minecraft"
            if not re.fullmatch(rb"[a-z0-9_.-]+" if namespace else rb"[a-z0-9_./-]+", raw):
                raise ValueError(f"Invalid Fabric registry identifier: {raw!r}")
            return raw.decode("ascii")

        registries = {}
        for _ in range(read_varint(data)):
            namespace = identifier_part(True)
            for _ in range(read_varint(data)):
                registry = namespace + ":" + identifier_part()
                flags = data.read(1)
                if registry in registries or flags not in (b"\0", b"\1"):
                    raise ValueError(f"Invalid Fabric registry header: {registry}")
                if flags == b"\0" and registry not in FabricRegistrySync.REQUIRED:
                    raise ValueError(f"Unsupported mandatory Fabric registry: {registry}")
                entries = registries[registry] = {}
                ids = set()
                last = 0
                for _ in range(read_varint(data)):
                    prefix = identifier_part(True) + ":"
                    for _ in range(read_varint(data)):
                        delta = read_varint(data)
                        first = last + (delta - 2**32 if delta >= 2**31 else delta)
                        count = read_varint(data)
                        if not count or first < 0 or first + count > 2**31:
                            raise ValueError(f"Invalid Fabric ID range in {registry}")
                        for last in range(first, first + count):
                            key = prefix + identifier_part()
                            if key in entries or last in ids:
                                raise ValueError(f"Duplicate Fabric registry entry: {registry} {key} {last}")
                            entries[key] = last
                            ids.add(last)
        if data.read(1):
            raise ValueError("Trailing Fabric registry bytes")
        for registry, required in FabricRegistrySync.REQUIRED.items():
            for key in required:
                if key not in registries.get(registry, {}):
                    raise ValueError(f"Missing Fabric registry entry: {registry} {key}")
        return registries

    def receive(self, data, send):
        channel = read_string(data)
        if channel == "minecraft:register" and not self.registered:
            if self.COMPLETE.encode() in data.read().split(b"\0"):
                send(0x02, string(channel) + self.CHANNEL.encode())
                self.registered = True
        elif channel == self.CHANNEL:
            if not self.registered or self.registries:
                raise ValueError("Unexpected Fabric registry sync packet")
            self.registries = self.decode(data)
            send(0x02, string(self.COMPLETE))


class CustomPayload:
    @staticmethod
    def _bytes(data):
        size = read_varint(data)
        raw = data.read(size)
        if len(raw) != size:
            raise EOFError("Truncated custom payload")
        return raw

    @classmethod
    def _text(cls, data):
        return cls._bytes(data).decode("utf-8")

    @staticmethod
    def _end(data):
        if data.read(1):
            raise ValueError("Trailing custom payload bytes")


class ForgeLuckPerms(CustomPayload):
    """Forge network version 0 for the LuckPerms builds with a mandatory channel."""

    HANDSHAKE = "forge:handshake"
    UPDATE = "luckperms:update"
    CHANNELS = (HANDSHAKE, UPDATE)

    def __init__(self):
        self.registered = False
        self.mods = {}
        self.channels = {}
        self.pending = None
        self.registries = {}
        self.configs = {}
        self.updates = []

    @classmethod
    def _map(cls, data, value):
        result = {}
        for _ in range(read_varint(data)):
            key = cls._text(data)
            if not key or key in result:
                raise ValueError(f"Invalid Forge map key: {key!r}")
            result[key] = value(data)
        return result

    def receive(self, data, send):
        channel = self._text(data)
        if channel == "minecraft:register" and not self.registered:
            offered = data.read().decode("utf-8").split("\0")
            if not all(name in offered for name in self.CHANNELS):
                raise ValueError(f"Missing required Forge channels: {offered}")
            send(2, string(channel) + b"".join(name.encode() + b"\0" for name in self.CHANNELS))
            self.registered = True
            return
        if channel != self.HANDSHAKE:
            return
        # Discriminators in Forge NetworkInitialization.CONFIG. Report no
        # installed client mods and only channels this protocol client handles.
        kind = read_varint(data)
        if kind == 1 and self.registered and not self.mods:  # ModVersions
            mods = self._map(data, lambda d: (self._text(d), self._text(d)))
            if not {"minecraft", "forge", "luckperms"} <= mods.keys():
                raise ValueError(f"Missing expected Forge mods: {list(mods)}")
            self.mods = mods
            response = b"\1\0"
        elif kind == 2 and self.mods and not self.channels:  # ChannelVersions
            channels = self._map(data, read_varint)
            if any(channels.get(name) != 0 for name in self.CHANNELS):
                raise ValueError(f"Incompatible Forge channels: {channels}")
            self.channels = channels
            response = b"\2" + varint(len(self.CHANNELS)) + b"".join(string(n) + b"\0" for n in self.CHANNELS)
        elif kind == 3 and self.channels and self.pending is None:  # RegistryList
            token = read_varint(data)
            names = [self._text(data) for _ in range(read_varint(data))]
            if len(set(names)) != len(names) or "" in names or read_varint(data):
                raise ValueError("Invalid Forge registry list or unsupported custom datapack registries")
            self.pending = set(names)
            response = b"\0" + varint(token)
        elif kind == 4 and self.pending:  # RegistryData and ForgeRegistry.Snapshot
            token = read_varint(data)
            name = self._text(data)
            if name not in self.pending:
                raise ValueError(f"Unexpected Forge registry: {name}")
            ids = self._map(data, read_varint)
            aliases = self._map(data, self._text)
            overrides = self._map(data, self._text)
            blocked = [read_varint(data) for _ in range(read_varint(data))]
            if len(set(ids.values())) != len(ids):
                raise ValueError(f"Duplicate Forge registry IDs: {name}")
            self.registries[name] = (ids, aliases, overrides, blocked)
            self.pending.remove(name)
            response = b"\0" + varint(token)
        elif kind == 5 and self.pending == set():  # ConfigData, no acknowledgement
            name = self._text(data)
            self.configs[name] = self._bytes(data)
            self._end(data)
            return
        else:
            raise ValueError(f"Unexpected Forge handshake message {kind}")
        self._end(data)
        send(2, string(self.HANDSHAKE) + response)

    def play_payload(self, data):
        if self._text(data) == self.UPDATE:
            # LuckPerms plugin messaging uses DataOutput.writeUTF. Keep any
            # received update local to this client, never relay to another server.
            update = read_nbt(data, 8)
            self._end(data)
            self.updates.append(update)


class NeoForgeTeamsNetwork(CustomPayload):
    """NeoForge's versioned payload negotiation for the 26.1–26.2 FTB protocol."""

    # ConnectionProtocol ordinals. Each pair is (serverbound, clientbound).
    # FTB registers the whole PLAY channel set as mandatory, including UI actions.
    # The headless clients only exercise team membership and chat.
    CHANNELS = {
        4: (("neoforge:extensible_enum_ack",), ("neoforge:extensible_enum_data",)),
        1: (("ftbteams:open_gui", "ftbteams:update_properties_request", "ftbteams:send_message",
             "ftbteams:create_party", "ftbteams:player_gui_operation", "ftbteams:toggle_chat_redirection",
             "ftblibrary:edit_nbt_response", "ftblibrary:sync_config_to_server_packet"),
            ("ftbteams:sync_teams", "ftbteams:sync_msg_history", "ftbteams:open_my_team_gui",
             "ftbteams:update_properties_response", "ftbteams:send_message_response",
             "ftbteams:update_presence", "ftbteams:toggle_chat_response", "ftblibrary:edit_config",
             "ftblibrary:edit_config_choice_packet", "ftblibrary:edit_nbt", "ftblibrary:sync_known_server_registries",
             "ftblibrary:sync_config_from_server_packet", "ftblibrary:sidebar_button_visibility",
             "ftblibrary:sync_game_stage", "ftblibrary:open_test_screen", "neoforge:recipe_content")),
    }

    def __init__(self):
        self.registered = self.negotiated = self.ready = False

    def _query(self):
        body = varint(len(self.CHANNELS))
        for protocol, flows in self.CHANNELS.items():
            body += varint(protocol) + varint(sum(map(len, flows)))
            for direction, names in enumerate(flows):
                for name in names:
                    # Identifier, payload version, Optional<PacketFlow>, optionality.
                    body += string(name) + string("1") + bytes((1, direction, name.startswith("neoforge:")))
        return body

    def _setup(self, data):
        # NetworkPayloadSetup maps each id to NetworkChannel(id, chosenVersion).
        remaining = set(self.CHANNELS)
        for _ in range(read_varint(data)):
            protocol = read_varint(data)
            if protocol not in remaining:
                raise ValueError(f"Unexpected NeoForge protocol {protocol}")
            remaining.remove(protocol)
            expected = set().union(*self.CHANNELS[protocol])
            for _ in range(read_varint(data)):
                name = self._text(data)
                if name not in expected or self._text(data) != name or self._text(data) != "1":
                    raise ValueError(f"Incompatible NeoForge channel {name}")
                expected.remove(name)
            if expected:
                raise ValueError(f"Missing NeoForge channels: {sorted(expected)}")
        self._end(data)
        if remaining:
            raise ValueError("Incomplete NeoForge network setup")

    def receive(self, data, send):
        channel = self._text(data)
        if channel == "neoforge:register":
            if self.registered or read_varint(data) != 0:
                raise ValueError("Unexpected NeoForge network query")
            self._end(data)
            send(2, string(channel) + self._query())
            self.registered = True
        elif channel == "neoforge:network":
            if not self.registered or self.negotiated:
                raise ValueError("Unexpected NeoForge network setup")
            self._setup(data)
            self.negotiated = True
        elif channel == "neoforge:extensible_enum_data":
            if not self.negotiated or self.ready:
                raise ValueError("Unexpected NeoForge enum check")
            for _ in range(read_varint(data)):
                name, direction = self._text(data), self._text(data)
                if direction not in ("CLIENTBOUND", "SERVERBOUND", "BIDIRECTIONAL") or data.read(1) != b"\0":
                    raise ValueError(f"Unsupported NeoForge enum extension {name}")
            self._end(data)
            send(2, string("neoforge:extensible_enum_ack"))
            self.ready = True
        elif channel == "neoforge:modded_network_setup_failed":
            raise ValueError("Server rejected NeoForge FTB channels")


class NeoForgeTeams(CustomPayload):
    """Decode Architectury and native NeoForge FTB Teams payloads."""

    SYNC = "ftbteams:sync_teams"
    PRESENCE = "ftbteams:update_presence"
    HISTORY = "ftbteams:sync_msg_history"
    REGISTRIES = "ftblibrary:sync_known_server_registries"
    TOGGLE = "ftbteams:toggle_chat_response"
    CHANNELS = (SYNC, PRESENCE, HISTORY)

    def __init__(self, protocol):
        self.network = NeoForgeTeamsNetwork() if protocol in (775, 776) else None
        self.channels = self.CHANNELS + (self.REGISTRIES if protocol == 766 else self.TOGGLE,)
        if self.network:
            self.channels += (self.REGISTRIES, "ftbteams:send_message_response", "neoforge:recipe_content")
        self.registries = None
        self.chat_redirected = False
        self.teams = {}
        self.players = {}
        self.history = None
        self.last_message = None
        self.manager = None
        self.team_id = None

    @staticmethod
    def _uuid(data):
        return uuid.UUID(bytes=data.read(16))

    @staticmethod
    def _flag(data):
        value = data.read(1)
        if value not in (b"\0", b"\1"):
            raise ValueError("Invalid FTB Teams flag")
        return value == b"\1"

    def _player(self, data):
        if self.network:
            online, team = self._flag(data), self._uuid(data)
            player, name = self._uuid(data), self._text(data)
        else:
            player, name = self._uuid(data), self._text(data)
            online, team = self._flag(data), self._uuid(data)
            if self._uuid(data) != player or self._text(data) != name:
                raise ValueError(f"Inconsistent FTB Teams profile for {name}")
        # GameProfile and its optional signed properties.
        for _ in range(read_varint(data)):
            self._text(data)
            self._text(data)
            if self._flag(data):
                self._text(data)
        return player, (name, online, team, {} if self.network else read_nbt(data))

    def _team(self, data):
        team = self._uuid(data)
        owner = self._uuid(data) if self._flag(data) else None
        kind, invalid = read_varint(data), self._flag(data)
        properties = {}
        for _ in range(read_varint(data)):
            prop, key = self._text(data), self._text(data)
            if self.network:
                prop = prop.removeprefix("ftbteams:")
                self._flag(data)  # playerEditable
                self._flag(data)  # hidden
            # The type definition comes first. Architectury sends all values
            # as strings, while the 26.1.x codec also uses typed binary values.
            if prop == "string":
                self._text(data)  # default
                read_varint(data)  # maximum length
                self._text(data)  # regex
            elif prop == "color":
                read_varint(data)
            elif prop == "boolean":
                self._flag(data)
            elif prop == "int":
                for _ in range(3):  # default, minimum, maximum
                    read_varint(data)
            elif self.network and prop == "string_set":
                for _ in range(read_varint(data)):
                    self._text(data)
                properties[key] = {self._text(data) for _ in range(read_varint(data))}
                continue
            else:
                raise ValueError(f"Unsupported FTB Teams property {prop} for {key}")
            if self.network and prop == "int":
                properties[key], = struct.unpack(">i", data.read(4))
            elif self.network and prop == "boolean":
                properties[key] = self._flag(data)
            else:
                properties[key] = self._text(data)
        members = {self._uuid(data): read_varint(data) for _ in range(read_varint(data))}
        return team, (owner, kind, invalid, properties, members, {} if self.network else read_nbt(data))

    def _mapping(self, data, decode):
        result = {}
        for _ in range(read_varint(data)):
            key = self._uuid(data)
            item_id, value = decode(data)
            if item_id != key or key in result:
                raise ValueError(f"Invalid FTB Teams mapping for {key}")
            result[key] = value
        return result

    def _icon(self, data):
        # Minecraft ItemStack.OPTIONAL_STREAM_CODEC and the component
        # types present in the vanilla advancement icons in this test world.
        count = read_varint(data)
        if not count:
            return None
        item, added, removed = read_varint(data), read_varint(data), read_varint(data)
        components = {}
        for _ in range(added):
            key = read_varint(data)
            if key == (9 if self.network else 6):  # item_name
                components[key] = read_nbt(data)
            elif self.network and key == 12:  # rarity
                components[key] = read_varint(data)
            elif self.network and key == 18:  # tooltip_display
                components[key] = self._flag(data), [read_varint(data) for _ in range(read_varint(data))]
            elif not self.network and key == 14:  # hide_additional_tooltip
                components[key] = True
            elif key == (72 if self.network else 48):  # banner_patterns
                components[key] = [(read_varint(data), read_varint(data)) for _ in range(read_varint(data))]
            elif key == (74 if self.network else 50):  # pot_decorations
                components[key] = [read_varint(data) for _ in range(read_varint(data))]
            else:
                raise ValueError(f"Unexpected advancement icon component {key}")
        return item, count, components, [read_varint(data) for _ in range(removed)]

    def _server_registries(self, data):
        dimensions = [self._text(data) for _ in range(read_varint(data))]
        advancements = {}
        for _ in range(read_varint(data)):
            key = self._text(data)
            if self._text(data) != key or key in advancements:
                raise ValueError(f"Invalid advancement entry {key}")
            advancements[key] = read_nbt(data), self._icon(data)
        self._end(data)
        self.registries = dimensions, advancements

    def play_payload(self, packet):
        channel = self._text(packet)
        if channel not in self.channels:
            return
        if self.network:
            data = packet
        else:
            data = io.BytesIO(self._bytes(packet))
            self._end(packet)
        if channel == "neoforge:recipe_content":
            if read_varint(data) or read_varint(data):
                raise ValueError("Unexpected modded recipes")
            self._end(data)
        elif channel == "ftbteams:send_message_response":
            self.last_message = self._uuid(data), read_nbt(data)
            self._end(data)
        elif channel == self.REGISTRIES:
            self._server_registries(data)
        elif channel == self.TOGGLE:
            self.chat_redirected = self._flag(data)
            self._end(data)
        elif channel == self.SYNC:
            manager = self._uuid(data)
            teams = self._mapping(data, self._team)
            players = self._mapping(data, self._player)
            active, full = self._uuid(data), self._flag(data)
            self._end(data)
            if full:
                if active not in teams:
                    raise ValueError("Initial FTB Teams sync has no active team")
                self.manager = manager
                self.teams, self.players = teams, players
            elif manager == self.manager:
                self.teams.update(teams)
                self.players.update(players)
            else:
                raise ValueError("Unexpected FTB Teams manager")
            self.team_id = active
        elif channel == self.PRESENCE:
            player, status = self._player(data)
            self._end(data)
            self.players[player] = status
        else:
            messages = []
            for _ in range(read_varint(data)):
                sender = self._uuid(data)
                timestamp = 0
                for shift in range(0, 70, 7):
                    part, = data.read(1)
                    timestamp |= (part & 127) << shift
                    if part < 128:
                        break
                else:
                    raise ValueError("Invalid FTB Teams message timestamp")
                messages.append((sender, timestamp, read_nbt(data)))
            self._end(data)
            self.history = messages


def login_hello(name, protocol):
    hello = string(name)
    if protocol in (759, 760):
        hello += b"\0"  # No profile key on this offline test instance.
    if protocol >= 764:
        hello += offline_uuid(name).bytes
    elif protocol >= 760:
        # Send the optional UUID as a regular client would. LuckPerms 5.4.57
        # reads this field before Minecraft supplies the offline profile.
        hello += b"\x01" + offline_uuid(name).bytes
    return hello


class Client:
    # Play-state ClientboundPingPacket / ServerboundPongPacket. Quilt registry
    # synchronization waits for this echo before sending the initial teleport.
    PLAY_PING = {
        755: (0x30, 0x1D), 756: (0x30, 0x1D), 757: (0x30, 0x1D), 758: (0x30, 0x1D),
        759: (0x2D, 0x1F), 760: (0x2F, 0x20), 761: (0x2E, 0x1F), 762: (0x32, 0x20),
        763: (0x32, 0x20), 764: (0x33, 0x23), 765: (0x33, 0x24), 766: (0x35, 0x27),
        767: (0x35, 0x27), 768: (0x37, 0x29), 769: (0x37, 0x2B), 770: (0x36, 0x2B),
        771: (0x36, 0x2C), 772: (0x36, 0x2C), 773: (0x3B, 0x2C), 774: (0x3B, 0x2C),
        775: (0x3D, 0x2D), 776: (0x3D, 0x2D), 777: (0x3E, 0x2D), 778: (0x3F, 0x2D),
    }

    def __init__(self, port, name, protocol, *, fabric_registry_sync=False, forge_luckperms=False,
                 neoforge_ftbteams=False):
        self.name = name
        self.protocol = protocol
        if fabric_registry_sync and protocol not in (774, 775, 776):
            raise ValueError(f"Unsupported Fabric registry protocol: {protocol}")
        self.fabric = FabricRegistrySync() if fabric_registry_sync else None
        if forge_luckperms and protocol not in (767, 768, 769):
            raise ValueError(f"Unsupported Forge LuckPerms protocol: {protocol}")
        self.forge = ForgeLuckPerms() if forge_luckperms else None
        if neoforge_ftbteams and (protocol not in (766, 767, 775, 776) or self.forge or self.fabric):
            raise ValueError(f"Unsupported NeoForge FTB Teams protocol: {protocol}")
        self.ftb = NeoForgeTeams(protocol) if neoforge_ftbteams else None
        self.ids = CHAT_PROTOCOLS[protocol]
        self.position = (0, 0, 0, 0, 0)
        self.messages = []
        self.error = None
        self.ready = threading.Event()
        self.socket = socket.create_connection((HOST, port), timeout=30)
        self.stream = self.socket.makefile("rb")
        try:
            hostname = HOST + "\0FORGE" if self.forge else HOST
            self.send(0, varint(protocol) + string(hostname) + struct.pack(">H", port) + varint(2))
            self.send(0, login_hello(name, protocol))
            for packet, data in self.handshake_packets("login"):
                if packet == 2:
                    break
                if packet == 4:  # Login plugin request. Vanilla clients decline the payload.
                    self.send(2, varint(read_varint(data)) + b"\0")
                elif packet == 0:
                    raise RuntimeError(read_string(data))
                else:
                    raise ValueError(f"Unexpected login packet: {packet}")
            if protocol >= 764:
                self.configure()
            self.socket.settimeout(30)
            threading.Thread(target=self.read_loop, daemon=True).start()
            if not self.ready.wait(25):
                raise TimeoutError(f"{name} did not receive initial position on protocol {protocol}")
            if self.error:
                raise RuntimeError(f"{name} failed to connect: {self.error}")
            if self.ftb:
                wait_until(lambda: self.error or (self.ftb.team_id and self.ftb.history is not None),
                           f"{name} did not receive initial FTB Teams data")
                if self.error:
                    raise RuntimeError(f"{name} failed to sync FTB Teams: {self.error}")
            if self.protocol == 754:
                # 1.16.5 leaves chat visibility unset until the first Client Information packet.
                # Locale, view distance, FULL visibility, colors, skin flags, right hand.
                self.send(0x05, string("en_us") + bytes((3, 0, 1, 127, 1)))
        except Exception:
            self.close()
            raise

    def close(self):
        with contextlib.suppress(OSError):
            self.socket.shutdown(socket.SHUT_RDWR)
        self.stream.close()
        self.socket.close()

    def send(self, packet, body):
        payload = varint(packet) + body
        self.socket.sendall(varint(len(payload)) + payload)

    def receive(self):
        data = io.BytesIO(self.stream.read(read_varint(self.stream)))
        return read_varint(data), data

    def handshake_packets(self, phase):
        # A stalled configuration task can keep sending keepalives indefinitely.
        deadline = time.monotonic() + 45
        last = "none"
        while True:
            remaining = deadline - time.monotonic()
            try:
                if remaining <= 0:
                    raise TimeoutError()
                self.socket.settimeout(remaining)
                packet, data = self.receive()
            except TimeoutError as exc:
                raise TimeoutError(f"{self.name}: {phase} timed out after 45s on protocol "
                                   f"{self.protocol} (last packet {last})") from exc
            last = f"0x{packet:02X}"
            yield packet, data

    def configure(self):
        self.send(0x03, b"")  # Login acknowledged.
        info = string("en_us") + bytes((3, 0, 1, 127, 1, 0, 1))
        if self.protocol >= 768:
            info += b"\0"  # All particles.
        self.send(0x00, info)
        if self.ftb and not self.ftb.network:
            # NeoForge's NetworkRegistry accepts additional play channels via
            # minecraft:register during configuration, before player placement.
            self.send(0x02, string("minecraft:register") + "\0".join(self.ftb.channels).encode())
        finish = 0x02 if self.protocol < 766 else 0x03
        known_packs = 0x0F if self.protocol >= 777 else 0x0E
        for packet, data in self.handshake_packets("configuration"):
            if packet == finish - 1:
                raise RuntimeError(read_nbt(data))
            if packet == finish:
                if self.fabric and not self.fabric.registries:
                    raise ValueError("Fabric configuration finished without registry sync")
                if self.forge and self.forge.pending != set():
                    raise ValueError("Forge configuration finished without completing registry sync")
                if self.ftb and self.ftb.network and not self.ftb.network.ready:
                    raise ValueError("NeoForge configuration finished before FTB channel negotiation")
                self.send(finish, b"")  # Finish configuration.
                return
            if packet == 0x01 and self.fabric:
                self.fabric.receive(data, self.send)
            elif packet == 0x01 and self.forge:
                self.forge.receive(data, self.send)
            elif packet == 0x01 and self.ftb and self.ftb.network:
                self.ftb.network.receive(data, self.send)
            elif self.protocol >= 766 and packet == known_packs:
                self.send(0x07, b"\0")  # No local registry data.
            elif packet in (finish + 1, finish + 2):  # Keep alive / ping.
                self.send(packet, data.read())

    def teleport(self, data):
        if self.protocol < 768:
            data.read(33)
        token = varint(read_varint(data))
        if self.protocol >= 777:
            # 26.3+ requires the resulting position and rotation alongside the teleport ID.
            *change, relative = struct.unpack(">3d24x2fI", data.read(60))
            self.position = tuple(v + self.position[i] if relative & (1 << i) else v
                                  for i, v in enumerate(change))
            token += struct.pack(">3d2f", *self.position)
        self.send(0, token)
        if self.ids.loaded is not None:
            self.send(self.ids.loaded, b"")

    def read_loop(self):
        ping, pong = self.PLAY_PING.get(self.protocol, (None, None))
        try:
            while True:
                packet, data = self.receive()
                if packet == self.ids.keepalive:
                    self.send(self.ids.reply, data.read())
                elif packet == ping:
                    self.send(pong, data.read())
                elif packet == 0x19 and self.forge:
                    self.forge.play_payload(data)
                elif self.ftb and packet == (0x18 if self.ftb.network else 0x19):
                    self.ftb.play_payload(data)
                elif packet == self.ids.position:
                    self.teleport(data)
                    self.ready.set()
                elif packet == self.ids.disconnect:
                    raise RuntimeError(read_nbt(data) if self.protocol >= 765 else read_string(data))
                elif packet == self.ids.receive_chat:
                    component = read_nbt(data) if self.protocol >= 765 else json.loads(read_string(data))
                    message = plain_text(component)
                    # 1.16–1.18 position byte / 1.19 chat type ID, then a boolean overlay flag.
                    overlay = read_varint(data) == (2 if self.protocol <= 759 else 1)
                    self.messages.append((message, overlay, component))
        except Exception as exc:
            self.error = exc
            self.ready.set()

    def chat(self, message):
        body = string(message)
        if self.protocol >= 759:
            body += struct.pack(">qq", int(time.time() * 1000), 0)
            if self.protocol in (759, 760):
                body += bytes(2)  # Empty signature, no signed preview.
                if self.protocol == 760:
                    body += bytes(2)  # No previous signatures and no rejected message.
            else:
                body += bytes(5)  # No signature, no offset, empty acknowledgement bitset.
                if self.protocol >= 770:
                    body += b"\0"  # LastSeenMessages.Update.IGNORE_CHECKSUM.
        self.send(self.ids.send_chat, body)

    def command(self, command):
        """Send a player command with no signable arguments on this offline server."""
        if self.protocol < 759:
            return self.chat("/" + command)
        if self.protocol >= 766:
            return self.send(self.ids.send_chat - 2, string(command))
        body = string(command) + struct.pack(">qq", int(time.time() * 1000), 0)
        # Empty argument signatures, preview flag (1.19–1.19.2), last-seen update.
        body += bytes({759: 2, 760: 4}.get(self.protocol, 5))
        self.send(self.ids.send_chat - 1, body)

    def expect(self, text, present=True, overlay=False):
        def received():
            if self.error:
                raise self.error
            return next((entry for entry in self.messages if text in entry[0] and overlay == entry[1]), None)

        if present:
            wait_until(received, f"{self.name} did not receive {text!r}")
        else:
            time.sleep(0.5)
            if received():
                raise AssertionError(f"{self.name} unexpectedly received {text!r}")
        print("PASS", self.name, "received" if present else "did not receive", text)
        if present:
            return received()[2]


def check_chat(server, config, cfg, protocol):
    def teleport(cmd):
        server.command(cmd, "Teleported")
        time.sleep(0.7)

    def reload_config(**values):
        cfg.update(values)
        config.write_text(json.dumps(cfg), encoding="utf-8")
        server.command("simplechat", "Settings are reloaded!")

    with contextlib.ExitStack() as clients:
        a = clients.enter_context(contextlib.closing(Client(server.port, PLAYERS[0], protocol)))
        a.chat("SoloChat")
        a.expect("SoloChat")
        a.expect("No players nearby")
        a.expect("No players nearby", False, overlay=True)

        b = clients.enter_context(contextlib.closing(Client(server.port, PLAYERS[1], protocol)))
        teleport("tp ChatBeta ChatAlpha")
        text = 'LocalChat $1 "test" \\ Привет &c %player%'
        a.chat(text)
        a.expect(text)
        check_style(b.expect(text), a.name, text)
        teleport("execute at ChatAlpha run tp ChatBeta ~100 ~ ~")
        a.chat("Edge100 Привет")
        b.expect("Edge100 Привет")
        teleport("execute at ChatAlpha run tp ChatBeta ~101 ~ ~")
        a.chat("Range101")
        a.expect("Range101")
        b.expect("Range101", False)
        a.chat("!GlobalChat")
        b.expect("GlobalChat")
        b.expect("!GlobalChat", False)
        reload_config(global_chat_format="[%luckperms:primary_group_name%|%luckperms:prefix%|"
                                         "%luckperms:suffix%|%ftbteams:team%] %player%: %message%")
        a.chat("!NoIntegrations")
        for player in (a, b):
            player.expect("[|||] ChatAlpha: NoIntegrations")

        notice = cfg["no_players_nearby_text"]
        reload_config(enable_world_chat=True, no_players_nearby_text="")
        a.chat("#WorldChat")
        b.expect("WorldChat")
        a.messages.clear()
        a.chat("QuietCheck")
        a.expect("QuietCheck")
        a.expect("No players nearby", False)
        teleport("tp ChatAlpha 0 90 0")
        teleport("execute in minecraft:the_nether run tp ChatBeta 0 90 0")
        a.chat("SameCoordinates")
        a.expect("SameCoordinates")
        b.expect("SameCoordinates", False)
        a.chat("#DimensionCheck")
        a.expect("DimensionCheck")
        b.expect("DimensionCheck", False)
        a.chat("!AcrossWorlds")
        b.expect("AcrossWorlds")
        reload_config(default_chat="world")
        b.chat("DefaultWorld")
        b.expect("DefaultWorld")
        a.expect("DefaultWorld", False)
        reload_config(enable_local_chat=False, default_chat="global")
        b.chat("DefaultGlobal")
        a.expect("[|||] ChatBeta: DefaultGlobal")
        teleport("tp ChatBeta ChatAlpha")
        reload_config(default_chat="local")
        b.chat("DisabledLocal")
        b.expect("This chat channel is disabled.")
        a.expect("DisabledLocal", False)
        b.chat("!ExplicitGlobal")
        a.expect("ExplicitGlobal")
        reload_config(enable_local_chat=True, enable_world_chat=False, enable_global_chat=False,
                      no_players_nearby_text=notice)
        a.messages.clear()
        a.chat("DefaultChannels")
        b.expect("DefaultChannels")
        a.expect("No players nearby", False)
        if sum("AcrossWorlds" in msg for msg, _, _ in b.messages) != 1:
            raise AssertionError("Unexpected duplicate global delivery")
        for player in (a, b):
            player.messages.clear()
        server.command("simplechat clear", "Chat cleared!")
        b.chat("AfterClear")
        for player in (a, b):
            player.expect("AfterClear")
            blanks = [msg for msg, overlay, _ in player.messages if not overlay and not msg.strip()]
            if blanks != ["\n" * 100]:
                raise AssertionError(f"{player.name} expected one chat clear packet, got {len(blanks)}")


def flat_world(protocol):
    return protocol is not None and 757 <= protocol <= 774


def provision(row, manifest, directory):
    if row["loader"] in matrix.META:
        return launcher(row, manifest)
    import forge_server
    vanilla = minecraft_server(row, manifest)
    command = forge_server.prepare(row, vanilla, WORK, directory)
    with zipfile.ZipFile(vanilla) as archive:
        return command, json.loads(archive.read("version.json")).get("protocol_version")


def run(row, manifest, jar, report, prepared=None):
    key = row["id"]
    WORK.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=WORK, prefix=key + "-") as tmp:
        directory = Path(tmp)
        command, protocol = prepared(directory) if prepared else provision(row, manifest, directory)
        (directory / "mods").mkdir(exist_ok=True)
        shutil.copyfile(jar, directory / "mods" / jar.name)
        server = Server(directory, command, flat=flat_world(protocol))
        try:
            server.wait("Done (", timeout=360)
            server.wait(f"{HOST}:{server.port}")
            server.wait("SimpleChat initialized")
            profile = directory / "config/simplechat.json"
            cfg = json.loads(profile.read_bytes())
            if cfg != json.loads((matrix.ROOT / "src/main/resources/simplechat.json").read_bytes()):
                raise AssertionError("Generated settings differ from embedded defaults")
            server.command("simplechat", "Settings are reloaded!")
            report["startup"] = True
            if protocol in CHAT_PROTOCOLS:
                print(f"Testing vanilla protocol {protocol}", flush=True)
                check_chat(server, profile, cfg, protocol)
                report["functional"] = True
        finally:
            try:
                server.close()
            finally:
                (WORK / f"{key}.log").write_text("".join(server.output), encoding="utf-8")
                if not report.get("startup"):
                    print("".join(server.output[-20:]), file=sys.stderr)


def verified(key):
    report_path = release.REPORTS / f"{key}.json"
    report = json.loads(report_path.read_bytes())
    jar = release.jar_for(key, release.version())
    if report["id"] != key or report["build"] is not True or (
            report["sha256"].lower() != hashlib.sha256(jar.read_bytes()).hexdigest()):
        raise ValueError(f"Cannot test an unverified JAR: {jar}")
    return jar, report, report_path


def check_clean(data, row, prepared=None):
    key = row["id"]
    jar, report, report_path = verified(key)
    for field in ("startup", "functional", "reason"):
        report.pop(field, None)
    try:
        run(row, data["releases"][row["minecraft"]], jar, report, prepared)
    except Exception as exc:
        if report.get("startup"):
            report["functional"] = False
        else:
            report["startup"] = False
        report["reason"] = str(exc)
        raise
    finally:
        if report["sha256"].lower() != hashlib.sha256(jar.read_bytes()).hexdigest():
            raise RuntimeError(f"{key} was rebuilt during the server test. Retest the new JAR.")
        matrix.write(report_path, json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(f"PASS {key} — startup, /simplechat" + (", vanilla clients and chat" if report.get("functional") else ""))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target")
    args = parser.parse_args()
    if os.getenv("MINECRAFT_EULA") != "true":
        parser.error("Set MINECRAFT_EULA=true only after accepting https://www.minecraft.net/eula")
    os.chdir(matrix.ROOT)
    data = json.loads(matrix.MATRIX.read_bytes())
    matrix.validate(data)
    row = release.targets(data).get(args.target)
    if not row:
        parser.error("Expected a target from the catalog")
    check_clean(data, row)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
