import io
import json
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import integration_checks
import smoke


class IntegrationChecks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.row = {"id": "1.20.1-fabric"}
        self.config = self.directory / "config/simplechat.json"
        self.config.parent.mkdir()
        self.config.write_text('{"chat_range": 85}', encoding="utf-8")
        self.server = Mock(directory=self.directory, port=1, output=[])
        self.players = [Mock() for _ in smoke.PLAYERS]
        for name, player in zip(smoke.PLAYERS, self.players):
            player.name = name

    def check(self, integration, version, protocol=763):
        with patch.object(smoke, "Client", side_effect=self.players) as client:
            result = integration_checks.check(self.server, protocol, integration, self.row, version)
            self.assertEqual(client.call_count, 2 if protocol in smoke.CHAT_PROTOCOLS else 0)
            return result

    def test_luckperms_local_storage_and_per_sender_metadata(self):
        integration_checks.server_settings("luckperms", self.directory, self.row, "5.4.88")
        settings = (self.directory / "config/luckperms/luckperms.conf").read_text(encoding="utf-8")
        self.assertIn('storage-method = "json"', settings)
        self.assertIn('messaging-service = "none"', settings)
        self.assertEqual(self.check("luckperms", "5.4.88"), {"commands": True, "functional": True})
        cfg = json.loads(self.config.read_bytes())
        self.assertEqual(cfg["chat_range"], 85)
        self.assertIn("%luckperms:prefix%", cfg["global_chat_format"])
        self.server.command.assert_any_call("lp user ChatAlpha parent set scprobe", "now only inherits")
        node = "simplechat.chat.global"
        self.server.command.assert_any_call(f"lp user ChatAlpha permission set {node} false", node)
        self.server.command.assert_any_call(f"lp user ChatAlpha permission unset {node}", node)
        self.players[0].expect.assert_any_call("You cannot use this chat channel.")
        self.players[1].expect.assert_any_call("PermissionDenied", False)
        for player in self.players:
            player.expect.assert_any_call("[scprobe|PrefixProbe|SuffixProbe] ChatAlpha: InGroup")
            player.expect.assert_any_call("[default||] ChatBeta: OtherUser")
            player.expect.assert_any_call("[scprobe|PrefixProbe|SuffixProbe] ChatAlpha: PermissionRestored")
            player.close.assert_called_once()

    def test_party_creation_is_a_player_command(self):
        self.check("ftbteams", "2001.2.0")
        self.assertIn("%ftbteams:team%", json.loads(self.config.read_bytes())["global_chat_format"])
        self.players[0].command.assert_called_once_with("ftbteams party create SCProbe")
        for player in self.players:
            player.expect.assert_any_call("[] ChatAlpha: BeforeParty")
            player.expect.assert_any_call("[SCProbe] ChatAlpha: InParty")
            player.expect.assert_any_call("[] ChatBeta: OtherPlayer")

    def test_legacy_team_command(self):
        self.check("ftbteams", "1604.1.0.16", 754)
        self.players[0].command.assert_called_once_with("ftbteams create SCProbe")

    def test_119_waits_for_the_new_party_before_chat(self):
        player = self.players[0]
        player.protocol, player.error, player.messages = 759, None, []

        def confirm_party(ready, description):
            player.command.assert_called_with("ftbteams list")
            player.chat.assert_called_once_with("!BeforeParty")
            player.messages.append(("", False, {"translate": "ftbteams.list", "with": ["Other"]}))
            self.assertFalse(ready())
            player.messages.append(("", False, {"translate": "ftbteams.list",
                                                "with": [{"extra": [{"text": "SCProbe"}]}]}))
            self.assertTrue(ready())

        with patch.object(smoke, "wait_until", side_effect=confirm_party) as wait:
            self.check("ftbteams", "1900.2.7-build.56", 759)
        wait.assert_called_once()
        player.chat.assert_called_with("!InParty")

    def test_both_mods_fill_the_same_message_for_both_recipients(self):
        self.check("both", {"luckperms": "5.4.88", "ftbteams": "2001.1.1-build.1"})
        for player in self.players:
            player.expect.assert_any_call("[scprobe|PrefixProbe|SuffixProbe|SCProbe] ChatAlpha: Together")
            player.expect.assert_any_call("[default|||] ChatBeta: Independent")

    def test_pb4_uses_each_sender_uuid_but_does_not_parse_player_input(self):
        self.check("placeholder", "2.1.3+1.20.1")
        self.assertIn("%player:uuid%", json.loads(self.config.read_bytes())["global_chat_format"])
        for player in self.players:
            for name in smoke.PLAYERS:
                player.expect.assert_any_call(f"[{smoke.offline_uuid(name)}] {name}: Raw %player:uuid% &c")

    def test_pb4_legacy_uses_online_count_and_preserves_input(self):
        self.check("placeholder", "0.1.0", 754)
        self.assertIn("%server:online%", json.loads(self.config.read_bytes())["global_chat_format"])
        for player in self.players:
            for name in smoke.PLAYERS:
                player.expect.assert_any_call(f"[2] {name}: Raw %server:online% &c")

    def test_vanish_hides_sender_and_does_not_count_hidden_recipient(self):
        integration_checks.server_settings("vanish", self.directory, self.row, "1.5.5")
        self.assertIn("disable-chat=false", (self.directory / "config/vanish.hocon").read_text(encoding="utf-8"))
        self.check("vanish", "1.5.5")
        a, b = self.players
        self.assertEqual([call.args for call in a.command.call_args_list], [("vanish",), ("vanish",)])
        b.expect.assert_any_call("HiddenChat", False)
        a.expect.assert_any_call("OnlyVisiblePlayer")
        b.expect.assert_any_call("No players nearby")
        b.expect.assert_any_call("ChatAlpha: VisibleAgain")

    def test_legacy_luckperms_reads_storage_settings_from_data_directory(self):
        integration_checks.server_settings("luckperms", self.directory, self.row, "5.3.9")
        config = (self.directory / "mods/luckperms/luckperms.conf").read_text(encoding="utf-8")
        self.assertIn('storage-method = "json"', config)
        self.assertIn("auto-install-translations = false", config)

    def test_command_only_result_does_not_certify_client_delivery(self):
        for integration in ("luckperms", "ftbteams", "placeholder", "vanish"):
            self.server.reset_mock()
            result = self.check(integration, "test", 999)
            self.assertTrue(self.server.command.called)
            self.assertTrue(result["commands"])
            self.assertIsNone(result["functional"])
            self.assertIn("999", result["reason"])

    def test_failure_reaches_runner_and_releases_both_clients(self):
        self.players[1].expect.side_effect = TimeoutError("delivery failed")
        with self.assertRaisesRegex(TimeoutError, "delivery failed"):
            self.check("luckperms", "5.4.88")
        for player in self.players:
            player.close.assert_called_once()


class ProtocolChanges(unittest.TestCase):
    def test_only_the_nickname_has_a_suggestion_and_player_colors_remain_literal(self):
        for key, value in (("clickEvent", "value"), ("click_event", "command")):
            click = {"action": "suggest_command", value: "/msg ChatAlpha "}
            chat = {"text": "raw &c", "color": "#AAAAAA"}
            line = {"text": "", "extra": [{"text": "ChatAlpha", key: click}, {"": ": "}, chat]}
            smoke.check_style(line, "ChatAlpha", "raw &c")
            chat["color"] = "red"
            with self.assertRaisesRegex(AssertionError, "color"):
                smoke.check_style(line, "ChatAlpha", "raw &c")
            chat["color"] = "gray"
            line[key] = click
            with self.assertRaisesRegex(AssertionError, "click"):
                smoke.check_style(line, "ChatAlpha", "raw &c")

    def test_login_includes_uuid_when_protocol_permits_it(self):
        name = "ChatAlpha"
        profile = smoke.offline_uuid(name).bytes
        for protocol, suffix in ((758, b""), (759, b"\0"), (760, b"\0\1" + profile),
                                 (761, b"\1" + profile), (763, b"\1" + profile), (764, profile)):
            self.assertEqual(smoke.login_hello(name, protocol), smoke.string(name) + suffix)

    @staticmethod
    def client(protocol):
        client = object.__new__(smoke.Client)
        client.protocol = protocol
        client.fabric = None
        client.forge = None
        client.ftb = None
        client.ids = smoke.CHAT_PROTOCOLS[protocol]
        client.send = Mock()
        return client

    def test_player_command_packet_generations(self):
        for protocol, packet, extra in ((754, 3, 0), (759, 3, 18), (760, 4, 20), (764, 4, 21),
                                         (766, 4, 0), (769, 5, 0), (773, 6, 0), (778, 7, 0)):
            with self.subTest(protocol=protocol):
                client = self.client(protocol)
                client.command("ftbteams list")
                number, body = client.send.call_args.args
                self.assertEqual(number, packet)
                data = io.BytesIO(body)
                self.assertEqual(smoke.read_string(data), "/ftbteams list" if protocol < 759 else "ftbteams list")
                self.assertEqual(len(data.read()), extra)

    def test_teleport_and_player_loaded_packets(self):
        for protocol, packet in ((767, None), (768, None), (769, 0x2A), (771, 0x2B), (775, 0x2C)):
            with self.subTest(protocol=protocol):
                client = self.client(protocol)
                token = smoke.varint(256)
                client.teleport(io.BytesIO((bytes(33) if protocol == 767 else b"") + token))
                client.send.assert_any_call(0, token)
                if packet is not None:
                    client.send.assert_any_call(packet, b"")
                else:
                    self.assertEqual(client.send.call_count, 1)

    def test_relative_teleport_acknowledges_resulting_position(self):
        client = self.client(777)
        client.position = (10, 20, 30, 40, 50)
        change = struct.pack(">3d24x2fI", 1, 2, 3, 4, 5, 0b01011)
        client.teleport(io.BytesIO(b"\x03" + change))
        client.send.assert_any_call(0, b"\x03" + struct.pack(">3d2f", 11, 22, 3, 44, 5))

    def test_quilt_registry_ping_precedes_first_teleport_and_is_not_a_keepalive(self):
        client = self.client(763)
        client.ready = Mock()
        token = struct.pack(">i", 1)
        client.receive = Mock(side_effect=[
            (0x32, io.BytesIO(token)),
            (0x23, io.BytesIO(bytes(8))),
            (0x3C, io.BytesIO(bytes(33) + b"\x03")),
            EOFError(),
        ])
        client.read_loop()
        self.assertIsInstance(client.error, EOFError)
        self.assertEqual([call.args for call in client.send.call_args_list],
                         [(0x20, token), (0x12, bytes(8)), (0, b"\x03")])

    def test_configuration_keepalives_cannot_extend_total_deadline(self):
        client = self.client(767)
        client.name = "ChatAlpha"
        client.socket = Mock()
        client.receive = Mock(return_value=(0x04, io.BytesIO(bytes(8))))
        with patch.object(smoke.time, "monotonic", side_effect=(100, 101, 146)):
            with self.assertRaisesRegex(TimeoutError, "configuration timed out after 45s.*0x04"):
                client.configure()
        client.socket.settimeout.assert_called_once_with(44)
        client.send.assert_any_call(0x04, bytes(8))

    def test_configuration_finishes_before_deadline(self):
        client = self.client(767)
        client.socket = Mock()
        client.receive = Mock(side_effect=[(0x0E, io.BytesIO()), (0x03, io.BytesIO())])
        client.configure()
        client.send.assert_any_call(0x07, b"\0")
        client.send.assert_called_with(0x03, b"")

    @staticmethod
    def registry_packets():
        s = smoke.string
        register = s("minecraft:register") + b"c:version\0fabric:registry/sync/complete"
        # Same namespace grouping as Fabric RegistrySyncPayload, with a backwards
        # ID delta from ftbteams:team_property (58) to brigadier:bool (0).
        registry = (s("fabric:registry/sync") + b"\1\0\2" +
                    s("command_argument_type") + b"\0\2" +
                    s("ftbteams") + b"\1\x39\2" + s("team") + s("team_property") +
                    s("brigadier") + b"\1" + smoke.varint(2**32 - 58) + b"\1" + s("bool") +
                    s("item") + b"\0\1" + s("ftblibrary") + b"\1" +
                    smoke.varint(1505) + b"\1" + s("icon_item"))
        return register, registry

    def test_fabric_sync_applies_maps_before_confirming_configuration(self):
        register, registry = self.registry_packets()
        for protocol in (774, 775, 776):
            with self.subTest(protocol=protocol):
                client = self.client(protocol)
                client.fabric = smoke.FabricRegistrySync()
                client.handshake_packets = Mock(return_value=[
                    (1, io.BytesIO(register)), (5, io.BytesIO(b"ping")),
                    (1, io.BytesIO(registry)), (3, io.BytesIO()),
                ])
                client.configure()
                self.assertEqual([c.args for c in client.send.call_args_list[2:]], [
                    (2, smoke.string("minecraft:register") + b"fabric:registry/sync"),
                    (5, b"ping"), (2, smoke.string("fabric:registry/sync/complete")), (3, b""),
                ])
                self.assertEqual(client.fabric.registries, {
                    "minecraft:command_argument_type": {"ftbteams:team": 57, "ftbteams:team_property": 58,
                                                        "brigadier:bool": 0},
                    "minecraft:item": {"ftblibrary:icon_item": 1505},
                })

    def test_vanilla_does_not_announce_or_acknowledge_fabric_channels(self):
        client = self.client(774)
        register, registry = self.registry_packets()
        client.handshake_packets = Mock(return_value=[
            (1, io.BytesIO(register)), (1, io.BytesIO(registry)), (3, io.BytesIO()),
        ])
        client.configure()
        self.assertEqual([c.args[0] for c in client.send.call_args_list], [3, 0, 3])

    def test_neoforge_announces_only_supported_ftb_channels_before_login(self):
        for protocol in (766, 767):
            client = self.client(protocol)
            client.ftb = smoke.NeoForgeTeams(protocol)
            client.handshake_packets = Mock(return_value=[(3, io.BytesIO())])
            client.configure()
            extra = (b"\0ftblibrary:sync_known_server_registries" if protocol == 766
                     else b"\0ftbteams:toggle_chat_response")
            self.assertEqual(client.send.call_args_list[-2].args, (
                2, smoke.string("minecraft:register") +
                b"ftbteams:sync_teams\0ftbteams:update_presence\0ftbteams:sync_msg_history" + extra))

    def test_neoforge_26_ftb_negotiates_directional_channels_and_checks_enums(self):
        for protocol in (775, 776):
            with self.subTest(protocol=protocol):
                self.check_neoforge_ftb_negotiation(protocol)

    def check_neoforge_ftb_negotiation(self, game_protocol):
        client = self.client(game_protocol)
        client.ftb = smoke.NeoForgeTeams(game_protocol)
        network = client.ftb.network
        s = smoke.string
        setup = s("neoforge:network") + b"\2"
        for protocol, (up, down) in network.CHANNELS.items():
            setup += bytes((protocol, len(up) + len(down)))
            for name in reversed(up + down):  # server ordering is independent
                setup += s(name) * 2 + s("1")
        enums = s("neoforge:extensible_enum_data") + b"\1" + s("ItemUseAnimation") + s("BIDIRECTIONAL") + b"\0"
        client.handshake_packets = Mock(return_value=[
            (1, io.BytesIO(s("neoforge:register") + b"\0")), (1, io.BytesIO(setup)),
            (1, io.BytesIO(enums)), (3, io.BytesIO()),
        ])
        client.configure()
        self.assertTrue(network.ready)
        self.assertEqual([x.args[0] for x in client.send.call_args_list], [3, 0, 2, 2, 3])
        request = io.BytesIO(client.send.call_args_list[2].args[1])
        self.assertEqual(smoke.read_string(request), "neoforge:register")
        self.assertEqual(smoke.read_varint(request), 2)
        channels = {}
        for _ in range(2):
            phase = smoke.read_varint(request)
            for _ in range(smoke.read_varint(request)):
                name = smoke.read_string(request)
                self.assertEqual(smoke.read_string(request), "1")
                channels[name] = (phase, request.read(3))
        self.assertEqual(request.read(), b"")
        self.assertEqual(len(channels), 26)
        self.assertEqual(channels["ftbteams:sync_teams"], (1, b"\1\1\0"))
        self.assertEqual(channels["ftblibrary:edit_nbt_response"], (1, b"\1\0\0"))
        self.assertEqual(channels["neoforge:extensible_enum_ack"], (4, b"\1\0\1"))
        self.assertEqual(client.send.call_args_list[-2].args, (2, s("neoforge:extensible_enum_ack")))

    def test_neoforge_26_ftb_rejects_missing_channels_and_extended_enums(self):
        s = smoke.string
        client = self.client(775)
        client.ftb = smoke.NeoForgeTeams(775)
        network = client.ftb.network
        client.handshake_packets = Mock(return_value=[(3, io.BytesIO())])
        with self.assertRaisesRegex(ValueError, "before FTB channel negotiation"):
            client.configure()
        network.receive(io.BytesIO(s("neoforge:register") + b"\0"), client.send)
        with self.assertRaisesRegex(ValueError, "Missing NeoForge channels"):
            network.receive(io.BytesIO(s("neoforge:network") + b"\1\1\0"), client.send)
        network.negotiated = True
        extended = s("neoforge:extensible_enum_data") + b"\1" + s("ItemUseAnimation") + s("CLIENTBOUND") + b"\1"
        with self.assertRaisesRegex(ValueError, "Unsupported NeoForge enum extension"):
            network.receive(io.BytesIO(extended), client.send)
        self.assertFalse(network.ready)

    def test_neoforge_26_ftb_native_snapshot_presence_and_recipe_data(self):
        ftb = smoke.NeoForgeTeams(775)
        s = smoke.string
        player = smoke.offline_uuid("ChatAlpha")
        p = player.bytes
        profile = p * 2 + s("ChatAlpha") + b"\0"
        props = (b"\3" + s("ftbteams:string") + s("ftbteams:display_name") + b"\1\0\0\0\0" + s("SCProbe") +
                 s("ftbteams:int") + s("ftbteams:lives_remaining") + b"\0\1\0\0\x7f\0\0\0\5" +
                 s("ftbteams:string_set") + s("ftbteams:team_stages") + b"\0\1\0\1" + s("first"))
        team = p + b"\0\0\0" + props + b"\1" + p + b"\6"
        snapshot = bytes(16) + b"\1" + p + team + b"\1" + p + b"\0" + profile + p + b"\1"
        ftb.play_payload(io.BytesIO(s(ftb.SYNC) + snapshot))
        self.assertEqual(ftb.team_id, player)
        self.assertEqual(ftb.teams[player][3], {"ftbteams:display_name": "SCProbe",
                                                 "ftbteams:lives_remaining": 5, "ftbteams:team_stages": {"first"}})
        self.assertEqual(ftb.players[player][:3], ("ChatAlpha", False, player))
        ftb.play_payload(io.BytesIO(s(ftb.PRESENCE) + b"\1" + profile))
        self.assertTrue(ftb.players[player][1])
        ftb.play_payload(io.BytesIO(s(ftb.HISTORY) + b"\0"))
        self.assertEqual(ftb.history, [])
        ftb.play_payload(io.BytesIO(s("neoforge:recipe_content") + b"\0\0"))
        with self.assertRaisesRegex(ValueError, "Unexpected modded recipes"):
            ftb.play_payload(io.BytesIO(s("neoforge:recipe_content") + b"\1\0"))

    def test_neoforge_26_library_native_registry_icons_and_chat(self):
        ftb = smoke.NeoForgeTeams(775)
        s = smoke.string
        key = s("minecraft:adventure/hero_of_the_village")
        title = b"\x08\0\1A"
        # A banner with one pattern, an item name, rarity and hidden pattern tooltip.
        icon = bytes([1, 25, 4, 0, 72, 1, 24, 9, 9]) + title + bytes([12, 1, 18, 0, 1, 72])
        body = b"\1" + s("minecraft:overworld") + b"\1" + key * 2 + title + icon
        ftb.play_payload(io.BytesIO(s(ftb.REGISTRIES) + body))
        self.assertEqual(list(ftb.registries[1].values()), [
            ("A", (25, 1, {72: [(24, 9)], 9: "A", 12: 1, 18: (False, [72])}, [])),
        ])
        player = smoke.offline_uuid("ChatAlpha")
        ftb.play_payload(io.BytesIO(s("ftbteams:send_message_response") + player.bytes + title))
        self.assertEqual(ftb.last_message, (player, "A"))

    def test_ftb_teams_initial_snapshot_presence_and_history(self):
        s = smoke.string
        p = smoke.offline_uuid("ChatAlpha")
        profile = p.bytes + s("ChatAlpha")
        player = profile + b"\0" + p.bytes + profile + b"\0\x0a\0"
        props = b"\1" + s("string") + s("ftbteams:display_name") + b"\0\0\0" + s("SCProbe")
        team = p.bytes + b"\0\0\0" + props + b"\1" + p.bytes + b"\6\x0a\0"
        snapshot = bytes(16) + b"\1" + p.bytes + team + b"\1" + p.bytes + player + p.bytes + b"\1"
        ftb = smoke.NeoForgeTeams(767)

        def receive(channel, data):
            ftb.play_payload(io.BytesIO(s(channel) + smoke.varint(len(data)) + data))

        receive(ftb.SYNC, snapshot)
        self.assertEqual(ftb.team_id, p)
        self.assertEqual(ftb.teams[p][3]["ftbteams:display_name"], "SCProbe")
        self.assertEqual(ftb.players[p], ("ChatAlpha", False, p, {}))
        receive(ftb.PRESENCE, profile + b"\1" + player[len(profile) + 1:])
        self.assertTrue(ftb.players[p][1])
        receive(ftb.HISTORY, b"\1" + p.bytes + smoke.varint(300) + b"\x08\0\2Hi")
        self.assertEqual(ftb.history, [(p, 300, "Hi")])
        receive(ftb.TOGGLE, b"\1")
        self.assertTrue(ftb.chat_redirected)
        with self.assertRaisesRegex(ValueError, "Trailing"):
            receive(ftb.SYNC, snapshot + b"\0")
        with self.assertRaisesRegex(EOFError, "Truncated"):
            ftb.play_payload(io.BytesIO(s(ftb.HISTORY) + b"\3\0"))

    def test_ftb_library_2006_known_server_registries_with_advancement_icons(self):
        ftb = smoke.NeoForgeTeams(766)
        s = smoke.string
        banner = s("minecraft:adventure/voluntary_exile")
        pot = s("minecraft:adventure/craft_decorated_pot_using_only_sherds")
        data = (b"\1" + s("minecraft:overworld") + b"\2" +
                banner * 2 + b"\x08\0\1A" + bytes([1, 25, 3, 0, 48, 1, 3, 12, 14, 6, 8, 0, 1, 66]) +
                pot * 2 + b"\x08\0\1C" + bytes([1, 26, 1, 0, 50, 4, 1, 2, 3, 4]))
        ftb.play_payload(io.BytesIO(s(ftb.REGISTRIES) + smoke.varint(len(data)) + data))
        dimensions, advancements = ftb.registries
        self.assertEqual(dimensions, ["minecraft:overworld"])
        self.assertEqual(list(advancements.values()), [
            ("A", (25, 1, {48: [(3, 12)], 14: True, 6: "B"}, [])),
            ("C", (26, 1, {50: [1, 2, 3, 4]}, [])),
        ])

    @staticmethod
    def forge_packets():
        s = smoke.string
        handshake = s("forge:handshake")
        return [
            s("minecraft:register") + b"forge:handshake\0luckperms:update\0forge:login\0",
            handshake + b"\1\3" + b"".join(s(mod) + s(mod.title()) + s("1.0")
                                              for mod in ("minecraft", "forge", "luckperms")),
            handshake + b"\2\2" + s("forge:handshake") + b"\0" + s("luckperms:update") + b"\0",
            handshake + b"\3\x17\1" + s("minecraft:item") + b"\0",
            handshake + b"\4\x18" + s("minecraft:item") + b"\1" + s("minecraft:stone") + b"\1\0\0\1\5",
            handshake + b"\5" + s("forge-server.toml") + s("[server]"),
        ]

    def test_forge_negotiates_luckperms_channel_and_applies_registry_snapshot(self):
        for protocol in (767, 768, 769):
            with self.subTest(protocol=protocol):
                client = self.client(protocol)
                client.forge = smoke.ForgeLuckPerms()
                packets = [(1, io.BytesIO(p)) for p in self.forge_packets()]
                client.handshake_packets = Mock(return_value=packets + [(3, io.BytesIO())])
                client.configure()
                handshake = smoke.string("forge:handshake")
                self.assertEqual([c.args for c in client.send.call_args_list[2:]], [
                    (2, smoke.string("minecraft:register") + b"forge:handshake\0luckperms:update\0"),
                    (2, handshake + b"\1\0"),
                    (2, handshake + b"\2\2" + smoke.string("forge:handshake") + b"\0" +
                     smoke.string("luckperms:update") + b"\0"),
                    (2, handshake + b"\0\x17"), (2, handshake + b"\0\x18"), (3, b""),
                ])
                self.assertEqual(client.forge.registries["minecraft:item"], ({"minecraft:stone": 1}, {}, {}, [5]))
                self.assertEqual(client.forge.configs["forge-server.toml"], b"[server]")
                client.forge.play_payload(io.BytesIO(smoke.string("luckperms:update") + b"\0\3abc"))
                self.assertEqual(client.forge.updates, ["abc"])

    def test_forge_rejects_incompatible_channel_or_incomplete_registry(self):
        packets = self.forge_packets()
        for i, bad in ((0, packets[0].replace(b"luckperms:update", b"other:update")),
                       (2, packets[2][:-1] + b"\1"), (3, packets[3][:-1] + b"\1"),
                       (4, packets[4][:-1]), (4, packets[4] + b"x"), (4, None)):
            with self.subTest(i=i, malformed=bad):
                client = self.client(767)
                client.forge = smoke.ForgeLuckPerms()
                stream = [(1, io.BytesIO(p)) for p in packets[:i]]
                if bad:
                    stream.append((1, io.BytesIO(bad)))
                client.handshake_packets = Mock(return_value=stream + [(3, io.BytesIO())])
                with self.assertRaises((EOFError, ValueError)):
                    client.configure()
                self.assertEqual(client.send.call_count, 2 + i)

    def test_fabric_missing_incomplete_or_duplicate_data_is_never_acknowledged(self):
        register, registry = self.registry_packets()
        for malformed in (None, registry[:-1], registry + b"\0",
                          registry.replace(b"team_property", b"team_propertx"),
                          registry.replace(b"icon_item", b"icon_iten"),
                          registry.replace(smoke.varint(2**32 - 58), b"\0")):
            with self.subTest(size=len(malformed or b"")):
                client = self.client(774)
                client.fabric = smoke.FabricRegistrySync()
                packets = [(1, io.BytesIO(register))]
                if malformed is not None:
                    packets.append((1, io.BytesIO(malformed)))
                client.handshake_packets = Mock(return_value=packets + [(3, io.BytesIO())])
                with self.assertRaises((EOFError, ValueError)):
                    client.configure()
                self.assertEqual(client.fabric.registries, {})
                self.assertEqual(client.send.call_count, 3)
                client.send.assert_called_with(2, smoke.string("minecraft:register") + b"fabric:registry/sync")


if __name__ == "__main__":
    unittest.main()
