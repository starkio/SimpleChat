"""Reproduce the server-only Minecraft 1.19 backport of Vanish 1.0.0."""

import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE_FILENAME = "vanish-1.0.0.jar"
SOURCE_SHA1 = "ec8c53f04d3e69d43716f63e1cb12a0926b98483"
SOURCE_URL = "https://cdn.modrinth.com/data/UL4bJFDY/versions/271PpWEn/vanish-1.0.0.jar"
VERSION = "1.0.0+1.19.simplechat.1"
FILENAME = f"vanish-{VERSION}.jar"
SHA1 = "f202528cc0a2214c06db0ec8d33e7dca0afef3c9"
FABRIC_API_SHA1 = "6d29acc99b293b2be7060df6d7c887812bd54e46"
ASM_VERSION = "9.10.1"
ASM = {
    "asm": "ada2141c0cc52ee8f5c48cd5fa4ce0e794f22236",
    "asm-tree": "e244332a17564c1d1572449399a842de35881be2",
    "asm-commons": "4229e4c55fd8e01c23f9fe9884075cc628aacc50",
}


def input_bytes(filename, digest, url, download):
    for folder in ("build/integration-cache", "build/smoke/libraries"):
        candidate = ROOT / folder / digest / filename
        if candidate.is_file():
            data = candidate.read_bytes()
            if hashlib.sha1(data).hexdigest() == digest:
                return data
    data = download(url)
    if hashlib.sha1(data).hexdigest() != digest:
        raise ValueError(f"Checksum mismatch: {filename}")
    return data


def build(download):
    raw = input_bytes(SOURCE_FILENAME, SOURCE_SHA1, SOURCE_URL, download)
    java = shutil.which("java")
    if not java:
        raise ValueError("JDK 17+ is required to build the optional Vanish 1.19 backport")
    source = ROOT / "scripts/compat/Vanish119Backport.java"
    with TemporaryDirectory() as work, zipfile.ZipFile(io.BytesIO(raw)) as archive:
        working = Path(work)
        extracted = working / "vanish"
        archive.extractall(extracted)
        libraries = []
        for module, digest in ASM.items():
            filename = f"{module}-{ASM_VERSION}.jar"
            url = f"https://maven.fabricmc.net/org/ow2/asm/{module}/{ASM_VERSION}/{filename}"
            path = working / filename
            path.write_bytes(input_bytes(filename, digest, url, download))
            libraries.append(str(path))
        subprocess.run([java, "-cp", os.pathsep.join(libraries), str(source), str(extracted)], check=True)
        metadata_path = extracted / "fabric.mod.json"
        metadata = json.loads(metadata_path.read_bytes())
        metadata["version"] = VERSION
        metadata["depends"]["minecraft"] = "1.19"
        fabric_modules = ("fabric-command-api-v2-", "fabric-lifecycle-events-v1-", "fabric-message-api-v1-")
        for dependency in metadata["jars"][:]:
            if Path(dependency["file"]).name.startswith(fabric_modules):
                (extracted / dependency["file"]).unlink()
                metadata["jars"].remove(dependency)
        metadata_path.write_bytes((json.dumps(metadata, indent=2) + "\n").encode())
        refmap_path = extracted / "vanish-refmap.json"
        refmap = refmap_path.read_text(encoding="utf-8").replace(
            "method_43514(Lnet/minecraft/class_2561;Z)V",
            "method_43514(Lnet/minecraft/class_2561;Lnet/minecraft/class_5321;)V",
        ).replace("Lnet/minecraft/class_7648;", "Lio/netty/util/concurrent/GenericFutureListener;")
        refmap_path.write_bytes(refmap.encode())
        result = io.BytesIO()
        with zipfile.ZipFile(result, "w") as output:
            for path in sorted(extracted.rglob("*"), key=lambda entry: entry.relative_to(extracted).as_posix()):
                if path.is_file():
                    info = zipfile.ZipInfo(path.relative_to(extracted).as_posix())
                    info.create_system = 0
                    output.writestr(info, path.read_bytes())
        data = result.getvalue()
        if hashlib.sha1(data).hexdigest() != SHA1:
            raise ValueError(f"Unexpected output checksum: {FILENAME}")
        return data


if __name__ == "__main__":
    import matrix

    destination = ROOT / "build/compat" / FILENAME
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(build(matrix.download))
    print(destination)
