"""Prepare a reviewable infrastructure diff. No upstream code is executed or installed."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess

BASE = Path(".upstream/stonecutter-template.json")
OUT = Path("build/updates")
REPOSITORY = "https://github.com/rotgruengelb/stonecutter-mod-template"


def snapshot(path):
    return json.loads(path.read_bytes())


def infrastructure(path):
    """Only text files from known infrastructure paths can enter a proposed patch."""
    if not re.fullmatch(r"[a-zA-Z0-9_./-]+", path) or ".." in path or path.startswith("/"):
        return False
    if path.startswith(("build-logic/", ".github/workflows/", "gradle/")):
        return path.endswith((".kt", ".kts", ".gradle", ".toml", ".properties", ".yml", ".yaml"))
    return "/" not in path and (path.endswith((".gradle", ".gradle.kts"))
                                or path in ("gradle.properties", "cliff.toml", "gradlew", "gradlew.bat"))


def git(path, *args):
    return subprocess.check_output(["git", "-C", str(path), *args])


def versions(path, commit):
    contents = set()
    matching = git(path, "ls-tree", "--name-only", commit).decode().splitlines()
    for filename in ("settings.gradle.kts", "stonecutter.properties.toml"):
        if filename in matching:
            source = git(path, "show", commit + ":" + filename).decode()
            contents.update(re.findall(r'(?:match\("|^\[(?:fabric|forge|neoforge|quilt)\.")(\d+\.\d+(?:\.\d+)?)"', source, re.M))
    return contents


def check(checkout=None):
    src = snapshot(BASE)
    base = src["commit"]
    if src["repository"] != REPOSITORY or src["branch"] != "main" or not re.fullmatch("[a-f0-9]{40}", base):
        raise ValueError(f"Unexpected upstream identity in {BASE}")
    OUT.mkdir(parents=True, exist_ok=True)
    if checkout:
        repo = Path(checkout)
        head = git(repo, "rev-parse", "HEAD").decode().strip()
    else:
        repo = OUT / "upstream.git"
        if not repo.exists():
            subprocess.run(["git", "init", "--bare", "--quiet", str(repo)], check=True)
        git(repo, "fetch", "--quiet", "--no-tags", "--depth=1", REPOSITORY + ".git", "refs/heads/main")
        head = git(repo, "rev-parse", "FETCH_HEAD").decode().strip()
        if base != head:
            git(repo, "fetch", "--quiet", "--no-tags", "--depth=1", REPOSITORY + ".git", base)
    diff_args = ("diff", "--no-ext-diff", "--no-renames", base, head)
    changed = git(repo, *diff_args, "--name-only", "-z").decode().strip("\0").split("\0")
    files = [p for p in changed if p and infrastructure(p)]
    extra = sorted(versions(repo, head) - versions(repo, base))
    details = {"base": base, "head": head, "versions": extra, "infrastructure": files, "clean": []}
    report = ["# Stonecutter Mod Template", "", f"[{base[:12]} → {head[:12]}]({REPOSITORY}/compare/{base}...{head})",
              "", "New versions in the template — " + (", ".join(extra) or "none"), ""]
    diff = bytearray()
    proposed = bytearray()
    for path in files:
        patch = git(repo, *diff_args, "--", path)
        diff.extend(patch)
        result = subprocess.run(["git", "apply", "--check", "--whitespace=nowarn", "-"],
                                input=patch, capture_output=True)
        if result.returncode:
            report.append(f"- {path} — requires manual integration")
        else:
            details["clean"].append(path)
            proposed.extend(patch)
            report.append(f"- {path} — patch context matches")
    if not files:
        report.append("No changes to infrastructure files.")
    report += ["", "The maintenance artifact contains `infrastructure.diff` and `candidate.patch`.",
               "This check covers Git patch context. Review the changes and run a full build before updating."]
    (OUT / "infrastructure.diff").write_bytes(diff)
    (OUT / "candidate.patch").write_bytes(proposed)
    (OUT / "upstream.json").write_text(json.dumps(details, indent=2) + "\n", encoding="utf-8")
    (OUT / "upstream.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print(f"{base[:12]} -> {head[:12]}: {len(files)} infrastructure changes. See {OUT}/upstream.md")
    return details


def mark_integrated(commit):
    source = snapshot(BASE)
    report = snapshot(OUT / "upstream.json")
    if (report["base"] != source["commit"] or report["head"] != commit
            or not re.fullmatch("[a-f0-9]{40}", commit)):
        raise ValueError("Run check and review a matching upstream report first")
    source["commit"] = commit
    BASE.write_text(json.dumps(source, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("check").add_argument("--checkout", help="Local template Git repository for offline review")
    commands.add_parser("mark-integrated").add_argument("commit")
    args = parser.parse_args()
    if args.action == "check":
        check(args.checkout)
    else:
        mark_integrated(args.commit)
