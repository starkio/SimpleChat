"""Exercise the verified release alone and with each exact optional mod on isolated servers."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import traceback

import integration_catalog as catalog
import integration_checks
import matrix
import release
import smoke


REPORTS = release.REPORTS.parent / "integrations"


def test(row, jar, digest, prepare, file, companion=None):
    name = catalog.report_name(row, file, companion)
    result = catalog.identity(row, file, digest)
    mod, version = file["id"], file["version"]
    files = [file]
    if companion:
        files.append(companion)
        result["also"] = catalog.identity(row, companion, digest)
        mod, version = "both", {f["id"]: f["version"] for f in files}
    try:
        with TemporaryDirectory(dir=smoke.WORK, prefix=row["id"] + "-") as tmp:
            folder = Path(tmp)
            command, protocol = prepare(folder)
            # Older LuckPerms selects console translations from the JVM locale.
            command = [command[0], "-Duser.language=en", "-Duser.country=US", *command[1:]]
            mods = folder / "mods"
            mods.mkdir(exist_ok=True)
            shutil.copyfile(jar, mods / jar.name)
            installed = {}
            for selected in files:
                for item in (selected, *selected["dependencies"]):
                    if item["id"] not in installed:
                        catalog.install(item, mods, matrix.download)
                        installed[item["id"]] = item["sha1"]
                    elif installed[item["id"]] != item["sha1"]:
                        raise ValueError("Conflicting optional dependencies")
                integration_checks.server_settings(selected["id"], folder, row, selected["version"])
            if {"fabric-api", "qfapi"} <= installed.keys():
                raise ValueError("Conflicting Fabric API implementations")
            server = smoke.Server(folder, command, flat=smoke.flat_world(protocol))
            try:
                server.wait("Done (", timeout=360)
                server.wait(f"{smoke.HOST}:{server.port}")
                server.wait("SimpleChat initialized")
                server.command("simplechat", "Settings are reloaded!")
                result["startup"] = True
                modes = {item.get("client", "vanilla") for item in files} - {"vanilla"}
                if len(modes) > 1:
                    raise ValueError(f"Conflicting client protocols: {sorted(modes)}")
                result.update(integration_checks.check(server, protocol, mod, row, version,
                                                       client=next(iter(modes), "vanilla")))
                if not result["functional"]:
                    raise AssertionError(result["reason"])
            finally:
                try:
                    server.close()
                    result["shutdown"] = True
                finally:
                    (REPORTS / (name + ".log")).write_text("".join(server.output), encoding="utf-8")
        if hashlib.sha256(jar.read_bytes()).hexdigest() != digest:
            raise ValueError(f"{jar.name} changed during testing")
    except Exception as exc:
        result["functional"] = False
        result["reason"] = str(exc)
        raise
    finally:
        matrix.write(REPORTS / (name + ".json"), json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(f"PASS {row['id']} {mod} {version} — two clients", flush=True)


def pending(data, row, report, selected, clean):
    results = catalog.results(data, row, report, REPORTS)
    remaining = [file for file in selected
                 if results.get(file["id"], {}).get(file["version"]) is not True]
    return remaining, clean and not (report.get("startup") is True and report.get("functional") is True)


def run(data, row, selected, clean, together=False, resume=False):
    key = row["id"]
    jar, report, _ = smoke.verified(key)
    release.artifact_validator()(row, jar)
    if resume:
        if together:
            raise ValueError("Joint runs need their own evidence. Run --together without --resume.")
        selected, clean = pending(data, row, report, selected, clean)
        if not selected and not clean:
            print(f"Already verified {key} for the selected files")
            return
    smoke.WORK.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    errors = []
    # Provision Forge only once. Each test gets an independent game directory, mods,
    # world, settings and player data. No test mod executes in the installer directory.
    with TemporaryDirectory(dir=smoke.WORK, prefix=key + "-setup-") as tmp:
        base = Path(tmp)
        launcher = smoke.provision(row, data["releases"][row["minecraft"]], base)

        def prepare(folder):
            if row["loader"] not in matrix.META:
                shutil.copytree(base, folder, dirs_exist_ok=True)
            return launcher

        if clean:
            try:
                smoke.check_clean(data, row, prepare)
            except Exception:
                traceback.print_exc()
                errors.append("clean")
        for file in selected[:1] if together else selected:
            try:
                test(row, jar, report["sha256"], prepare, file, selected[1] if together else None)
            except Exception:
                traceback.print_exc()
                errors.append("both" if together else file["id"] + " " + file["version"])
    if errors:
        raise SystemExit(f"FAIL {key} — {', '.join(errors)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target")
    parser.add_argument("--integration", choices=["all", *catalog.MODS], default="all")
    parser.add_argument("--versions", default="bounds", help="minimum, latest, bounds, all or an exact version")
    parser.add_argument("--clean", action="store_true", help="Also run the full suite without optional mods")
    parser.add_argument("--resume", action="store_true", help="Skip passed scenarios with matching JAR and dependency hashes")
    parser.add_argument("--together", action="store_true", help="Test LuckPerms and FTB Teams in a single chat template")
    args = parser.parse_args()
    if os.getenv("MINECRAFT_EULA") != "true":
        parser.error("Set MINECRAFT_EULA=true only after accepting https://www.minecraft.net/eula")
    os.chdir(matrix.ROOT)
    data = json.loads(matrix.MATRIX.read_bytes())
    matrix.validate(data)
    row = release.targets(data).get(args.target)
    if not row:
        parser.error("Expected a target from the catalog")
    if args.together and (args.integration != "all" or args.versions not in ("minimum", "latest")):
        parser.error("--together requires --integration all and --versions minimum or latest")
    mods = catalog.PAIR if args.together else catalog.MODS
    if args.integration != "all":
        mods = (args.integration,)
    selected = [file for mod in mods for file in catalog.select(catalog.profiles(data, row, mod), args.versions)]
    if not selected and not (args.clean and args.integration == "all" and args.versions in
                             ("bounds", "minimum", "latest", "all")):
        parser.error(f"No compatible profile for {args.target} {args.integration} {args.versions}")
    if args.together and len(selected) != 2:
        parser.error("--together requires compatible LuckPerms and FTB Teams profiles")
    run(data, row, selected, args.clean, args.together, args.resume)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
