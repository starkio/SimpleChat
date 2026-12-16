"""Run the current Quilt development build on a native Quilt server."""
import json
import shutil
import subprocess
import sys

import matrix
import release
import smoke


def main(key, java):
    data = json.loads(matrix.MATRIX.read_bytes())
    row = release.targets(data)[key]
    if row["loader"] != "quilt":
        raise ValueError("Expected a Quilt build")
    command, _ = smoke.launcher(row, data["releases"][row["minecraft"]])
    command[0] = java
    directory = matrix.ROOT / "versions" / key / "run"
    mods = directory / "mods"
    mods.mkdir(parents=True, exist_ok=True)
    settings = directory / "server.properties"
    if not settings.exists():
        settings.write_text("server-ip=127.0.0.1\nonline-mode=true\nenable-rcon=false\n", encoding="ascii")
    # Keep one stable filename while changing development versions.
    jar = release.jar_for(key, release.version())
    shutil.copyfile(jar, mods / "simplechat-local.jar")
    return subprocess.call(command, cwd=directory)


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
