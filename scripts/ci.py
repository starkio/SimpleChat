"""Split the compatibility matrix into bounded jobs and retain diagnostics for every target."""
import argparse
from collections import defaultdict, deque
import json
import math
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
from threading import Thread
import time

import release


REPOSITORY_FAILURE = re.compile(
    r"Received status code (?:429|5\d\d) from server|Could not resolve plugin artifact|"
    r"(?:SocketTimeoutException|ConnectException): |Connection reset|Remote host terminated the handshake",
    re.IGNORECASE,
)


class RepositoryFailure(RuntimeError):
    """Gradle could not retrieve a dependency or plugin."""


def changed(old, new):
    before, after = release.targets(old), release.targets(new)
    missing = before.keys() - after.keys()
    if missing:
        raise ValueError("Refresh removed targets. Review the upstream metadata: " + ", ".join(sorted(missing)))
    return {k: v for k, v in after.items()
            if before.get(k) != v or old["releases"][v["minecraft"]] != new["releases"][v["minecraft"]]}


def batches(rows):
    groups = defaultdict(list)
    for key, row in rows.items():
        groups[int(row["java"])].append(key)
    # Leave room for partially filled JDK groups. Six worst-case builds fit in six hours.
    size = min(6, max(4, math.ceil(len(rows) / 240)))
    jobs = []
    for java, keys in sorted(groups.items()):
        for offset in range(0, len(keys), size):
            group = keys[offset:offset + size]
            jobs.append({"jdk": java, "targets": " ".join(group), "name": group[0],
                         "minutes": 25 + 55 * len(group)})
    if not 1 <= len(jobs) <= 256:
        raise ValueError(f"Cannot dispatch {len(jobs)} matrix jobs")
    return {"include": jobs}


def tail_run(cmd, timeout, log, env=None):
    tail = deque(maxlen=180)
    cause = []
    tool_errors = deque(maxlen=3)
    underlying = None
    repository_error = None
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          encoding="utf-8", errors="replace", env=env,
                          start_new_session=os.name != "nt") as p:
        def stream():
            nonlocal underlying, repository_error
            for line in p.stdout:
                log.write(line)
                log.flush()
                print(line, end="", flush=True)
                tail.append(line)
                if line.startswith("* What went wrong:"):
                    cause.clear()
                    cause.append(line)
                elif cause and len(cause) < 40:
                    cause.append(line)
                elif not cause and re.match(r'^(?:Exception in thread "[^"]+" )?[\w.$]+(?:Exception|Error):', line):
                    tool_errors.append(line.strip())
                if line.startswith("Caused by: ") and not line.startswith("Caused by: org.gradle."):
                    underlying = line.strip()
                if REPOSITORY_FAILURE.search(line) and not repository_error:
                    repository_error = line.strip()

        reader = Thread(target=stream, daemon=True)
        reader.start()
        try:
            p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            # Kill only the wrapper and children created for this target.
            if os.name == "nt":
                subprocess.run(["taskkill.exe", "/PID", str(p.pid), "/T", "/F"], check=False)
                if p.poll() is None:
                    p.kill()
            else:
                os.killpg(p.pid, signal.SIGKILL)
            p.wait()
            raise
        finally:
            reader.join(timeout=5)
    if p.returncode:
        detail = "".join(cause).split("* Try:")[0][:2300].strip() if cause else "".join(tail)[-2300:]
        if tool_errors and cause:
            detail = "\n".join(tool_errors) + "\n" + detail
        if underlying and underlying not in detail:
            detail = underlying[:450] + "\n" + detail
        if repository_error:
            if repository_error not in detail:
                detail = repository_error[:450] + "\n" + detail
            raise RepositoryFailure(f"{cmd[0]} returned {p.returncode}: {detail}")
        raise RuntimeError(f"{cmd[0]} returned {p.returncode}: {detail}")


def build_gradle(args, timeout, log, offline):
    try:
        tail_run(args, timeout, log)
    except RepositoryFailure as error:
        if offline or os.getenv("GITHUB_ACTIONS") != "true":
            raise
        env = os.environ.copy()
        mirror = "central" if env.get("SIMPLECHAT_MAVEN_MIRROR") == "google" else "google"
        env["SIMPLECHAT_MAVEN_MIRROR"] = mirror
        message = f"Dependency retrieval failed. Retrying once with the {mirror} Maven Central endpoint."
        print(message, flush=True)
        log.write(message + "\n")
        log.flush()
        time.sleep(10)
        retry_args = [*args, "--refresh-dependencies"] if "Could not resolve plugin artifact" in str(error) else args
        tail_run(retry_args, timeout, log, env=env)


def build(keys, timeout=1500, offline=False, project_cache_dir=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    rows = release.targets()
    mod_version = release.version()
    release.REPORTS.mkdir(parents=True, exist_ok=True)
    failures = []
    for key in keys:
        row = rows[key]
        path = release.REPORTS / (key + ".json")
        print(f"::group::{key}", flush=True)
        stage = "build"
        try:
            command = str(Path("gradlew.bat" if os.name == "nt" else "gradlew").resolve())
            args = [command, "buildAndCollect", "-Ptarget=" + key,
                    "--no-daemon", "--console=plain", "--stacktrace"]
            if offline:
                args.append("--offline")
            if project_cache_dir:
                args.extend(["--project-cache-dir", project_cache_dir])
            with path.with_suffix(".log").open("w", encoding="utf-8") as log:
                build_gradle(args, timeout, log, offline)
            if os.getenv("MINECRAFT_EULA") == "true":
                stage = "startup"
                env = os.environ.copy()
                # The launcher and toolchain use different JDKs on older targets.
                java_home = env.get("JAVA_HOME_" + str(row["java"]) + "_X64")
                if java_home:
                    env["JAVA_HOME"] = java_home
                    env["PATH"] = str(Path(java_home) / "bin") + os.pathsep + env["PATH"]
                with path.with_suffix(".log").open("a", encoding="utf-8") as log:
                    seconds = 1800 if row["loader"] in ("forge", "neoforge") else 480
                    if row.get("profiles"):
                        stage = "integrations"
                        mode = release.integration_mode(row)
                        tail_run([sys.executable, "scripts/integration_smoke.py", key, "--clean",
                                  "--versions", mode], seconds + (1050 if mode == "bounds" else 3500), log, env=env)
                    else:
                        tail_run([sys.executable, "scripts/smoke.py", key], seconds, log, env=env)
            stage = "verification"
            release.validate(row, mod_version)
        except Exception as exc:
            failures.append(key)
            report = {"id": key, "build": False}
            if path.exists():
                try:
                    report.update(json.loads(path.read_bytes()))
                except (ValueError, TypeError):
                    pass
            report["id"] = key
            if stage == "verification" and report.get("build") is True and any(
                    report.get(k) is False for k in ("startup", "functional")):
                # Rebuilding an identical archive retains its failed server evidence.
                stage = "startup"
            if stage == "integrations":
                # The clean run and optional profiles write independent evidence.
                print(f"::error::{key} failed optional mod checks, see build/reports/integrations.")
                continue
            elif stage == "startup":
                if report.get("startup") is not True:
                    report["startup"] = False
                else:
                    report["functional"] = False
            else:
                report["build"] = False
                report.pop("sha256", None)
                report.pop("startup", None)
                report.pop("functional", None)
            report["reason"] = str((report.get("reason") if stage == "startup" else None)
                                   or f"{stage}: {exc}")[:2500]
            path.write_text(json.dumps(report, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"::error::{key} failed {stage}, see its report.")
        finally:
            print("::endgroup::")
    if failures:
        raise SystemExit("Failed targets: " + ", ".join(failures))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("plan").add_mutually_exclusive_group()
    plan.add_argument("--changed", action="store_true")
    plan.add_argument("--minecraft")
    plan.add_argument("--release-tag")
    run = commands.add_parser("build")
    run.add_argument("targets", nargs="+")
    run.add_argument("--timeout", type=int, default=1500, help="Seconds per Gradle invocation")
    run.add_argument("--offline", action="store_true")
    run.add_argument("--project-cache-dir")
    args = cli.parse_args()
    if args.command == "plan":
        selected = release.targets()
        if args.changed:
            previous = json.loads(subprocess.check_output(["git", "show", "HEAD:versions/matrix.json"]))
            selected = changed(previous, json.loads(release.MATRIX.read_bytes()))
        elif args.minecraft is not None:
            games = release.parse_minecraft_option(args.minecraft)
            selected = release.minecraft_targets(selected, games)
        elif args.release_tag:
            games = release.tag_scope(args.release_tag, release.version())
            if games:
                selected = release.minecraft_targets(selected, games)
        print(json.dumps(batches(selected), separators=(",", ":")))
    else:
        if args.timeout < 1:
            cli.error("timeout must be positive")
        build(args.targets, args.timeout, args.offline, args.project_cache_dir)
