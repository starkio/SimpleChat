"""Daily dependency reports and a review-only GitHub proposal for a tested matrix."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET

import ci
import release
import upstream

OUT = upstream.OUT
DOCS = Path("docs/COMPATIBILITY.md")
BRANCH = "automation/minecraft-updates"
REGISTRIES = {
    "gradle": "https://services.gradle.org/versions/current",
    "stonecutter": "https://maven.kikugie.dev/releases/dev/kikugie/stonecutter/maven-metadata.xml",
    "loomx": "https://maven.kikugie.dev/releases/dev/kikugie/loomx/maven-metadata.xml",
    "loom": "https://maven.fabricmc.net/net/fabricmc/fabric-loom/maven-metadata.xml",
    "neoforge-moddev": "https://maven.neoforged.net/releases/net/neoforged/moddev-gradle/maven-metadata.xml",
    "forgegradle": "https://plugins.gradle.org/m2/net/minecraftforge/gradle/net.minecraftforge.gradle.gradle.plugin/maven-metadata.xml",
    "renamer": "https://plugins.gradle.org/m2/net/minecraftforge/renamer/net.minecraftforge.renamer.gradle.plugin/maven-metadata.xml",
    "foojay": "https://plugins.gradle.org/m2/org/gradle/toolchains/foojay-resolver/org.gradle.toolchains.foojay-resolver.gradle.plugin/maven-metadata.xml",
}


def pin(filename, pattern):
    value = re.search(pattern, Path(filename).read_text(encoding="utf-8"), re.M)
    if not value:
        raise ValueError(f"No pinned version matching {pattern} in {filename}")
    return value.group(1)


def installed():
    pins = {name: pin("gradle/libs.versions.toml", rf'^{name}\s*=\s*"([^"]+)"')
            for name in REGISTRIES if name not in ("loom", "gradle")}
    pins["gradle"] = pin("gradle/wrapper/gradle-wrapper.properties", r"/gradle-([\d.]+)-bin\.zip")
    pins["loom"] = pin("gradle.properties", r"^loomx\.loom_version\s*=\s*(\S+)")
    return pins


def latest(name):
    with urllib.request.urlopen(REGISTRIES[name], timeout=45) as stream:
        if name == "gradle":
            return json.load(stream)["version"]
        versions = ET.parse(stream).findall("versioning/versions/version")
        return max((v.text for v in versions if v.text and re.fullmatch(r"\d+(?:\.\d+)+", v.text)),
                   key=lambda s: tuple(map(int, s.split("."))))


def tools():
    pins = installed()
    with ThreadPoolExecutor(max_workers=5) as pool:
        changes = {key: value for key, value in zip(REGISTRIES, pool.map(latest, REGISTRIES))
                   if value != pins[key]}
    OUT.mkdir(parents=True, exist_ok=True)
    lines = ["# Изменения инструментов сборки", ""]
    for key, version in changes.items():
        lines.append(f"- [{key}]({REGISTRIES[key]}) — закреплено {pins[key]}, стабильный канал {version}")
    (OUT / "tools.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (OUT / "tools.json").write_text(json.dumps(changes, indent=2) + "\n", encoding="utf-8")
    print(f"Checked {len(pins)} tools, {len(changes)} differences. See {OUT}/tools.md")


def prepare():
    old = json.loads(release.MATRIX.read_bytes())
    subprocess.run([sys.executable, "scripts/matrix.py", "refresh"], check=True)
    subprocess.run([sys.executable, "scripts/matrix.py", "check"], check=True)
    new = json.loads(release.MATRIX.read_bytes())
    changed = ci.changed(old, new)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "targets.json").write_text(json.dumps(changed, indent=2) + "\n", encoding="utf-8")
    lines = ["# Minecraft, загрузчики и интеграции", ""]
    previous = release.targets(old)
    additions = [v for v in new["releases"] if v not in old["releases"]]
    with_loader = {row["minecraft"] for row in new["targets"]}
    unavailable = [v for v in additions if v not in with_loader]
    (OUT / "unavailable.json").write_text(json.dumps(unavailable) + "\n", encoding="utf-8")
    lines.append("Новые стабильные версии Minecraft — " + (", ".join(additions) or "нет"))
    for key, row in changed.items():
        before = previous.get(key, {})
        details = [f"JDK {row['java']}", row["mappings"], row["artifact"]]
        for name, value in row.get("integrations", {}).items():
            if before.get("integrations", {}).get(name) != value:
                details.append(f"{name} {value or 'нет'}")
            elif before.get("profiles", {}).get(name) != row.get("profiles", {}).get(name):
                details.append(f"{name} — обновлены файлы или зависимости ({len(row['profiles'][name])} версий)")
        lines.append(f"- {key} — " + ", ".join(details))
    (OUT / "changes.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as stream:
            stream.write("changed=" + ("true" if changed else "false") + "\n")
    print(f"{len(changed)} targets to build. See {OUT}/changes.md")


def gh(*args):
    return subprocess.check_output(["gh", *args], encoding="utf-8").strip()


def save_body(channel, body):
    link = f"{os.environ['GITHUB_SERVER_URL']}/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{os.environ['GITHUB_RUN_ID']}"
    path = OUT / (channel + "-body.md")
    content = body[:60000] + f"\n\n[Проверки, логи и артефакты]({link})\n"
    path.write_text(content, encoding="utf-8")
    return str(path)


def issue(channel, title, body):
    filename = save_body(channel, body)
    title = f"[SimpleChat/{channel}] {title}"
    open_issues = json.loads(gh("issue", "list", "--state", "open", "--search", f'"{title}" in:title',
                                "--json", "number,title", "--limit", "100"))
    existing = next((i for i in open_issues if i["title"] == title), None)
    if existing:
        gh("issue", "edit", str(existing["number"]), "--body-file", filename)
    else:
        gh("issue", "create", "--title", title, "--body-file", filename)


def push_candidate(base, body):
    def git(*args):
        subprocess.run(["git", *args], check=True)

    paths = (release.MATRIX, DOCS)
    source = Path("build/proposal")
    filename = save_body("pr", body)
    base_ref = "origin/" + base
    previous = subprocess.check_output(["git", "rev-parse", base_ref], text=True).strip()
    if previous != os.environ["GITHUB_SHA"]:
        raise ValueError("Default branch changed while testing the candidate")
    # Preserve any changes made by maintainers to the automation branch.
    bot_email = "41898282+github-actions[bot]@users.noreply.github.com"
    git("config", "user.name", "github-actions[bot]")
    git("config", "user.email", bot_email)
    remote = "origin/" + BRANCH
    if subprocess.run(["git", "show-ref", "--verify", "--quiet", "refs/remotes/" + remote]).returncode == 0:
        emails = subprocess.check_output(["git", "log", "--format=%ae", base_ref + ".." + remote], text=True)
        files = subprocess.check_output(["git", "diff", "--name-only", base_ref + "..." + remote], text=True)
        if set(emails.splitlines()) - {bot_email} or set(files.splitlines()) - {p.as_posix() for p in paths}:
            raise ValueError("Automation branch contains manual changes")
        git("switch", "--create", BRANCH, "--track", remote)
        git("merge", "--no-edit", base_ref)
    else:
        git("switch", "-c", BRANCH)
    for path in paths:
        if path.is_symlink() or path.parent.is_symlink():
            raise ValueError(f"Unexpected symlink at {path}")
        path.write_bytes((source / path).read_bytes())
    git("add", "--", *(str(p) for p in paths))
    if subprocess.run(["git", "diff", "--cached", "--quiet"]).returncode:
        git("commit", "-m", "chore: refresh verified Minecraft matrix")
    git("push", "origin", f"HEAD:refs/heads/{BRANCH}")
    pulls = json.loads(gh("pr", "list", "--head", BRANCH, "--base", base, "--state", "open", "--json", "number"))
    if pulls:
        gh("pr", "edit", str(pulls[0]["number"]), "--body-file", filename)
    else:
        gh("pr", "create", "--head", BRANCH, "--base", base, "--draft", "--body-file", filename,
           "--title", "Обновление матрицы Minecraft и загрузчиков")


def result_summary(keys):
    lines = ["", "## Проверенные комбинации", ""]
    failed = []
    for key in keys:
        path = Path("build/checked") / release.REPORTS / (key + ".json")
        row = json.loads(path.read_bytes()) if path.exists() else {}
        flags = ", ".join(f"{k}={row[k]}" for k in ("build", "startup", "functional") if k in row)
        lines.append(f"- {key} — {flags or 'нет отчёта'}")
        if row.get("build") is not True or any(row.get(k) is False for k in ("startup", "functional")):
            failed.append(f"{key}\n{row.get('reason') or 'Проверить логи запуска.'}")
    if failed:
        lines.extend(["", "## Ошибки", ""])
        for detail in failed:
            lines.append("    " + detail[:1300].replace("\n", "\n    "))
    return "\n".join(lines), bool(failed)


def propose():
    base = os.environ["BASE_BRANCH"]
    if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("GITHUB_REF") != "refs/heads/" + base:
        raise ValueError("Proposal creation is restricted to the default branch workflow")
    OUT.mkdir(parents=True, exist_ok=True)
    if os.environ["DISCOVER_RESULT"] != "success":
        issue("sources", "Ошибка получения метаданных", "Проверьте журнал задания discover и ответы официальных источников.")
    if (OUT / "upstream.json").exists():
        template = upstream.snapshot(OUT / "upstream.json")
        if template["head"] != template["base"]:
            issue("template", "Обновление Stonecutter Mod Template", (OUT / "upstream.md").read_text(encoding="utf-8"))
    if (OUT / "tools.json").exists() and upstream.snapshot(OUT / "tools.json"):
        issue("tools", "Обновления Gradle и плагинов", (OUT / "tools.md").read_text(encoding="utf-8"))
    if (OUT / "unavailable.json").exists():
        games = upstream.snapshot(OUT / "unavailable.json")
        if games:
            issue("loaders", "Новые версии Minecraft без загрузчиков",
                  "Пока нет подтверждённых комбинаций для " + ", ".join(games) +
                  ". Проверка повторится по расписанию.")
    if not (OUT / "targets.json").exists():
        return
    changes = upstream.snapshot(OUT / "targets.json")
    if not changes:
        return
    checks, failed = result_summary(changes)
    summary = (OUT / "changes.md").read_text(encoding="utf-8") + "\n" + checks
    if os.environ["BUILD_RESULT"] != "success" or failed:
        issue("matrix", "Требуется адаптация матрицы", "Проверка кандидата не прошла.\n\n" + summary)
        return
    summary += "\n\nПроверка матрицы, тесты ядра и сборка изменённых целей прошли. Неуказанные проверки сервера не запускались."
    try:
        push_candidate(base, summary)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        issue("matrix", "Требуется адаптация матрицы", f"Не удалось обновить ветку или PR. Проверьте разрешения и конфликты.\n\n    {exc}\n\n" + summary)
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("tools", "prepare", "propose"))
    args = parser.parse_args()
    {"tools": tools, "prepare": prepare, "propose": propose}[args.action]()
