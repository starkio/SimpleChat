"""Assertions for optional integrations on disposable, local smoke servers."""

import contextlib
import json

import smoke


def server_settings(integration, directory, row, version):
    if integration == "luckperms":
        # Fabric 5.3.9 resolves luckperms.conf from its data directory, even
        # though translations already live under config/luckperms.
        base = "mods" if version == "5.3.9" else "config"
        path = directory / base / "luckperms/luckperms.conf"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('storage-method = "json"\nmessaging-service = "none"\n'
                        'auto-install-translations = false\nwatch-files = false\n', encoding="utf-8")
    elif integration == "vanish":
        # Exercise visibility checks even when the provider permits hidden players to talk.
        path = directory / "config/vanish.hocon"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("disable-chat=false\n", encoding="utf-8")


def _template(server, format_string):
    profile = server.directory / "config/simplechat.json"
    settings = json.loads(profile.read_bytes())
    settings.update(global_chat_format=format_string, enable_global_chat=True)
    profile.write_text(json.dumps(settings), encoding="utf-8")
    server.command("simplechat", "Settings are reloaded!")


def _expect_both(sender, recipient, text, expected):
    sender.chat("!" + text)
    for player in (sender, recipient):
        player.expect(expected + text)


def _luckperms(server, clients, version):
    # Wait for each asynchronous LuckPerms command before proceeding.
    server.command("lp creategroup scprobe 90", "was successfully created")
    server.command("lp group scprobe meta setprefix 90 PrefixProbe", "set at a priority")
    server.command("lp group scprobe meta setsuffix 90 SuffixProbe", "set at a priority")
    since = len(server.output)
    server.command("lp group scprobe meta info", "PrefixProbe")
    server.wait("SuffixProbe", since)
    if not clients:
        return
    a, b = clients
    _template(server, "[%luckperms:primary_group_name%|%luckperms:prefix%|%luckperms:suffix%] %player%: %message%")
    _expect_both(a, b, "BeforeGroup", f"[default||] {a.name}: ")
    server.command(f"lp user {a.name} parent set scprobe", "now only inherits")
    _expect_both(a, b, "InGroup", f"[scprobe|PrefixProbe|SuffixProbe] {a.name}: ")
    _expect_both(b, a, "OtherUser", f"[default||] {b.name}: ")
    node = "simplechat.chat.global"
    server.command(f"lp user {a.name} permission set {node} false", node)
    a.chat("!PermissionDenied")
    a.expect("You cannot use this chat channel.")
    b.expect("PermissionDenied", False)
    server.command(f"lp user {a.name} permission unset {node}", node)
    _expect_both(a, b, "PermissionRestored", f"[scprobe|PrefixProbe|SuffixProbe] {a.name}: ")


def _team_command(server, command, label):
    # FTB command feedback may use translation keys. Check Brigadier success directly.
    server.command(f"execute store success score #check scprobe run {command}")
    server.command(f"execute if score #check scprobe matches 1 run say {label}", label)


def _ftbteams(server, clients, version):
    create = "ftbteams create" if version.startswith("1604.") else "ftbteams party create"
    if not clients:
        server.command("scoreboard objectives add scprobe dummy")
        _team_command(server, "ftbteams list", "SCTeamsListed")
        return
    a, b = clients
    _template(server, "[%ftbteams:team%] %player%: %message%")
    _expect_both(a, b, "BeforeParty", f"[] {a.name}: ")
    # FTB checks the command source during parsing, before /execute as can replace it.
    a.command(f"{create} SCProbe")
    if a.protocol == 759:
        # In 1.19 a chat packet can overtake a command queued on the server thread.
        # A second player command on the same connection confirms party creation.
        a.command("ftbteams list")

        def party_listed():
            if a.error:
                raise a.error
            return any(isinstance(component, dict) and component.get("translate") == "ftbteams.list"
                       and "SCProbe" in smoke.plain_text(component.get("with", []))
                       for _, _, component in a.messages)

        smoke.wait_until(party_listed, "FTB Teams did not list the new party")
    _expect_both(a, b, "InParty", f"[SCProbe] {a.name}: ")
    _expect_both(b, a, "OtherPlayer", f"[] {b.name}: ")


def _placeholder(server, clients, version):
    legacy = version.startswith("0.")
    token = "server:online" if legacy else "player:uuid"
    _template(server, f"[%{token}%] %player:name%: %message%")
    if clients:
        for sender, recipient in (clients, clients[::-1]):
            value = len(clients) if legacy else smoke.offline_uuid(sender.name)
            expected = f"[{value}] {sender.name}: "
            _expect_both(sender, recipient, f"Raw %{token}% &c", expected)


def _vanish(server, clients, version):
    _template(server, "%player%: %message%")
    if not clients:
        return
    a, b = clients
    server.command(f"tp {b.name} {a.name}", "Teleported")
    server.command(f"op {a.name}", a.name)
    _expect_both(a, b, "BeforeVanish", f"{a.name}: ")
    a.command("vanish")
    a.chat("!HiddenChat")
    b.expect("HiddenChat", False)
    b.chat("OnlyVisiblePlayer")
    b.expect("OnlyVisiblePlayer")
    a.expect("OnlyVisiblePlayer")
    b.expect("No players nearby")
    a.command("vanish")
    _expect_both(a, b, "VisibleAgain", f"{a.name}: ")


def _both(server, clients, versions):
    _luckperms(server, clients, versions["luckperms"])
    _ftbteams(server, clients, versions["ftbteams"])
    if clients:
        a, b = clients
        _template(server, "[%luckperms:primary_group_name%|%luckperms:prefix%|%luckperms:suffix%|"
                          "%ftbteams:team%] %player%: %message%")
        _expect_both(a, b, "Together", f"[scprobe|PrefixProbe|SuffixProbe|SCProbe] {a.name}: ")
        _expect_both(b, a, "Independent", f"[default|||] {b.name}: ")


def check(server, protocol, integration, row, version, *, client="vanilla"):
    """Verify commands on every server. A null functional result never certifies chat."""
    handler = {"luckperms": _luckperms, "ftbteams": _ftbteams, "placeholder": _placeholder,
               "vanish": _vanish, "both": _both}[integration]
    print(f"Testing {row['id']} with {integration} {version} (protocol {protocol})", flush=True)
    if protocol not in smoke.CHAT_PROTOCOLS:
        handler(server, None, version)
        return {"commands": True, "functional": None,
                "reason": f"No test clients for protocol {protocol}. Commands only."}
    start = len(server.output)
    with contextlib.ExitStack() as stack:
        options = {} if client == "vanilla" else {client.replace("-", "_"): True}
        clients = [stack.enter_context(contextlib.closing(smoke.Client(server.port, name, protocol, **options)))
                   for name in smoke.PLAYERS]
        handler(server, clients, version)
    failures = ("SimpleChat placeholder unavailable", "Cannot verify Vanish visibility",
                "Cannot check LuckPerms permissions", "Fabric chat hook failed")
    if any(marker in line for line in server.output[start:] for marker in failures):
        raise AssertionError(f"{integration} lookup failed")
    return {"commands": True, "functional": True}
