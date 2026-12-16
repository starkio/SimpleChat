"""Isolate plugin versions, keep diagnostics on failure and finish the entire matrix."""
import argparse
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--minecraft")
    parser.add_argument("--loader")
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    sys.path.insert(0, str(Path("scripts").resolve()))
    import ci
    rows = ci.release.targets()
    if args.minecraft is not None:
        rows = ci.release.minecraft_targets(rows, ci.release.parse_minecraft_option(args.minecraft))
    selected = [key for key, row in rows.items() if not args.loader or args.loader == row["loader"]]
    if not selected:
        parser.error("No such game/loader combination")
    try:
        ci.build(selected, offline=args.offline, project_cache_dir=".gradle/child")
    finally:
        subprocess.run([sys.executable, "scripts/matrix.py", "docs", "--reports",
                        "build/reports/compatibility", "--output", "build/reports/compatibility.md"], check=True)


if __name__ == "__main__":
    main()
