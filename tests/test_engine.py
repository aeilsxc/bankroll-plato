"""Tests complets pour Bankroll (plateau 8x8 Plato 28 cases, Chance en coin, maisons, 6 modes, API)."""

from __future__ import annotations

import os
import random
import tempfile
import time
import unittest

from app import create_app
from bankroll.board import (
    AUCTION_INDEX,
    BOARD_SIZE,
    BOARD_SPACES,
    CHANCE_INDEX,
    JAIL_INDEX,
    NEW_YORK_INDEX,
    PUBLIC_INDICES,
)
from bankroll.engine import (
    GameError,
    calc_rent,
    create_room_state,
    join_room,
    manage_bots,
    perform_action,
    serialize_for_player,
    start_game,
    tick_room,
    update_settings,
)
from bankroll.storage import RoomStorage


class FixedRNG(random.Random):
    """RNG déterministe permettant de contrôler les lancers de dé."""

    def __init__(self, rolls: list[int] | None = None):
        super().__init__(42)
        self._rolls = list(rolls or [])

    def randint(self, a: int, b: int) -> int:
        if self._rolls:
            return self._rolls.pop(0)
        return super().randint(a, b)


class TestBankrollEngine(unittest.TestCase):
    def _make_started_game(self, num_players: int = 4, mode: str = "classic", rules_override: dict | None = None):
        state, host_auth = create_room_state("TEST01", "Alice", mode=mode)
        tokens = {"p1": host_auth["token"]}
        names = ["Bob", "Charlie", "Diane", "Éva", "Félix"]
        for i in range(num_players - 1):
            state, auth = join_room(state, names[i])
            tokens[auth["player_id"]] = auth["token"]

        if rules_override:
            state, _ = update_settings(
                state,
                host_auth["token"],
                {"mode": mode, "rules": rules_override, "apply_preset": False},
            )
        state, _ = start_game(state, host_auth["token"], rng=random.Random(123))
        return state, tokens

    def test_plato_board_28_single_chance_corner_and_six_reroll(self):
        self.assertEqual(BOARD_SIZE, 28)
        self.assertEqual(len(BOARD_SPACES), 28)
        chance_spaces = [sp["index"] for sp in BOARD_SPACES if sp["type"] == "chance"]
        self.assertEqual(chance_spaces, [CHANCE_INDEX])

        state, tokens = self._make_started_game(num_players=6, mode="classic")
        self.assertEqual(len(state["players"]), 6)

        cashes = [
            next(p for p in state["players"] if p["id"] == pid)["cash"]
            for pid in state["turn_order"]
        ]
        self.assertEqual(cashes, [1000, 1100, 1200, 1300, 1400, 1500])

        # Premier joueur lance un 6 -> Mexico (6), achète ($170), rejoue !
        cur_id = state["turn_order"][0]
        tok = tokens[cur_id]
        state, _ = perform_action(state, tok, "roll", rng=FixedRNG([6]))
        self.assertEqual(state["last_dice"]["seq"], 1)
        self.assertEqual(state["last_move"]["from"], 0)
        self.assertEqual(state["last_move"]["to"], 6)
        self.assertEqual(state["last_move"]["steps"], 6)
        self.assertFalse(state["last_move"]["teleport"])

        self.assertEqual(state["phase"], "buy_decision")
        state, _ = perform_action(state, tok, "buy")
        self.assertTrue(any(d["amount"] == -170 and d["space_index"] == 6 for d in state["recent_deltas"]))

        # Grâce au 6, c'est toujours au même joueur en phase 'roll'
        self.assertEqual(state["phase"], "roll")
        self.assertEqual(state["turn_order"][state["turn_index"]], cur_id)

        # Lancer un 2 -> avance à Delhi (8), refuse d'acheter -> phase end_turn
        state, _ = perform_action(state, tok, "roll", rng=FixedRNG([2]))
        self.assertGreater(state["last_dice"]["seq"], 1)
        self.assertEqual(state["last_move"]["to"], 8)
        self.assertEqual(state["phase"], "buy_decision")
        state, _ = perform_action(state, tok, "decline")
        self.assertEqual(state["phase"], "end_turn")

    def test_triple_six_sends_to_jail_and_bail_and_jail_rent(self):
        state, tokens = self._make_started_game(num_players=3, mode="classic")
        p_id = state["turn_order"][0]
        tok = tokens[p_id]
        p = next(x for x in state["players"] if x["id"] == p_id)

        state["properties"]["1"]["owner"] = p_id

        # 3 six d'affilée -> Prison (case 7, 3 tours)
        state, _ = perform_action(state, tok, "roll", rng=FixedRNG([6]))  # case 6 Mexico
        state, _ = perform_action(state, tok, "decline")
        state, _ = perform_action(state, tok, "roll", rng=FixedRNG([6]))  # case 12 Rome
        state, _ = perform_action(state, tok, "decline")
        state, _ = perform_action(state, tok, "roll", rng=FixedRNG([6]))  # 3e 6 -> Prison 7
        self.assertEqual(p["position"], JAIL_INDEX)
        self.assertEqual(p["jail_turns"], 3)
        self.assertTrue(state["last_move"]["teleport"])

        self.assertGreater(calc_rent(state, 1), 0)
        state["rules"]["jail_rent_collection"] = False
        self.assertEqual(calc_rent(state, 1), 0)
        state["rules"]["jail_rent_collection"] = True

        if state["phase"] == "end_turn":
            state, _ = perform_action(state, tok, "end_turn")
        for _ in range(2):
            cur = state["turn_order"][state["turn_index"]]
            state, _ = perform_action(state, tokens[cur], "roll", rng=FixedRNG([1]))
            if state["phase"] == "buy_decision":
                state, _ = perform_action(state, tokens[cur], "decline")
            if state["phase"] == "end_turn":
                state, _ = perform_action(state, tokens[cur], "end_turn")

        self.assertEqual(state["turn_order"][state["turn_index"]], p_id)
        cash_before = p["cash"]
        state, _ = perform_action(state, tok, "pay_jail")
        self.assertEqual(p["jail_turns"], 0)
        self.assertEqual(p["cash"], cash_before - 150)

    def test_monopoly_build_3_max_public_multiplier_and_80pct_sell(self):
        state, tokens = self._make_started_game(num_players=3, mode="classic", rules_override={"win_goal": 10000})
        p_id = state["turn_order"][0]
        tok = tokens[p_id]
        p = next(x for x in state["players"] if x["id"] == p_id)
        p["cash"] = 5000

        # 4 propriétés publiques (3, 11, 17, 24)
        for idx, expected_rent in zip(PUBLIC_INDICES, [50, 100, 150, 200]):
            state["properties"][str(idx)]["owner"] = p_id
            self.assertEqual(calc_rent(state, PUBLIC_INDICES[0]), expected_rent)

        # Villes bleu ciel : Bangkok(1), Le Caire(2), Madrid(4)
        state["properties"]["1"]["owner"] = p_id
        state["properties"]["2"]["owner"] = p_id
        with self.assertRaises(GameError):
            perform_action(state, tok, "build", {"space_index": 1})

        state["properties"]["4"]["owner"] = p_id
        self.assertEqual(calc_rent(state, 1), BOARD_SPACES[1]["rents"][1])
        for lvl in range(1, 4):
            state, _ = perform_action(state, tok, "build", {"space_index": 1})
            self.assertEqual(state["properties"]["1"]["buildings"], lvl)
        with self.assertRaises(GameError):
            perform_action(state, tok, "build", {"space_index": 1})

        # Revente à 80% de 100 + 3*60 = 280 -> 224
        cash_before = p["cash"]
        state, res = perform_action(state, tok, "sell", {"space_index": 1})
        self.assertEqual(res["refund"], 224)
        self.assertEqual(p["cash"], cash_before + 224)
        self.assertIsNone(state["properties"]["1"]["owner"])
        self.assertEqual(state["properties"]["1"]["buildings"], 0)

    def test_plato_swap_auction_plus_100_each(self):
        state, tokens = self._make_started_game(num_players=3, mode="classic")
        p1, p2, p3 = state["turn_order"]
        state["properties"]["1"]["owner"] = p1
        state["properties"]["2"]["owner"] = p2
        state["properties"]["4"]["owner"] = p3

        p1_obj = next(x for x in state["players"] if x["id"] == p1)
        p2_obj = next(x for x in state["players"] if x["id"] == p2)
        p1_obj["position"] = AUCTION_INDEX - 4
        c1_before, c2_before = p1_obj["cash"], p2_obj["cash"]

        state, _ = perform_action(state, tokens[p1], "roll", rng=FixedRNG([4]))
        self.assertEqual(state["phase"], "swap_auction")
        state, _ = perform_action(state, tokens[p1], "swap_select", {"space_index": 1})
        state, _ = perform_action(state, tokens[p2], "swap_offer", {"space_index": 2})
        state, _ = perform_action(state, tokens[p3], "swap_offer", {"pass": True})
        self.assertEqual(state["pending_action"]["stage"], "choose_offer")

        state, _ = perform_action(state, tokens[p1], "swap_accept", {"player_id": p2})
        self.assertEqual(state["properties"]["1"]["owner"], p2)
        self.assertEqual(state["properties"]["2"]["owner"], p1)
        self.assertEqual(p1_obj["cash"], c1_before + 100)
        self.assertEqual(p2_obj["cash"], c2_before + 100)

    def test_chance_corner_records_positive_flag_and_recent_moves(self):
        state, tokens = self._make_started_game(num_players=3, mode="classic")
        p1 = state["turn_order"][0]
        p1_obj = next(x for x in state["players"] if x["id"] == p1)
        p1_obj["position"] = CHANCE_INDEX - 3
        state["chance_deck"] = ["goto_jail"]

        state, _ = perform_action(state, tokens[p1], "roll", rng=FixedRNG([3]))
        self.assertEqual(p1_obj["position"], JAIL_INDEX)
        self.assertIsNotNone(state["last_chance"])
        self.assertFalse(state["last_chance"]["positive"])
        self.assertEqual(len(state["recent_moves"]), 2)
        self.assertEqual(state["recent_moves"][0]["to"], CHANCE_INDEX)
        self.assertEqual(state["recent_moves"][1]["trigger"], "chance")

    def test_debt_recovery_and_bankruptcy(self):
        state, tokens = self._make_started_game(num_players=3, mode="classic")
        p1, p2, _ = state["turn_order"]
        p1_obj = next(x for x in state["players"] if x["id"] == p1)
        p1_obj["cash"] = 100
        p1_obj["position"] = NEW_YORK_INDEX - 2
        state["properties"]["1"]["owner"] = p1
        state["properties"]["25"]["owner"] = p2
        state["properties"]["26"]["owner"] = p2
        state["properties"][str(NEW_YORK_INDEX)]["owner"] = p2
        state["properties"][str(NEW_YORK_INDEX)]["buildings"] = 3

        state, _ = perform_action(state, tokens[p1], "roll", rng=FixedRNG([2]))
        self.assertEqual(state["phase"], "debt_recovery")
        state, _ = perform_action(state, tokens[p1], "sell", {"space_index": 1})
        self.assertTrue(p1_obj["bankrupt"])

    def test_all_six_innovative_modes(self):
        st_dyn, _ = self._make_started_game(3, mode="dynamic_market")
        self.assertIsNotNone(st_dyn["market_event"])

        st_opa, tok_opa = self._make_started_game(3, mode="hostile_takeover")
        p1, p2, _ = st_opa["turn_order"]
        st_opa["properties"]["1"]["owner"] = p2
        p1_obj = next(x for x in st_opa["players"] if x["id"] == p1)
        p1_obj["cash"] = 2000
        st_opa, _ = perform_action(st_opa, tok_opa[p1], "roll", rng=FixedRNG([1]))
        self.assertEqual(st_opa["phase"], "takeover_decision")
        st_opa, _ = perform_action(st_opa, tok_opa[p1], "takeover")
        self.assertEqual(st_opa["properties"]["1"]["owner"], p1)

        st_chaos, tok_chaos = self._make_started_game(3, mode="chaos_powers")
        cp = st_chaos["turn_order"][0]
        cp_obj = next(x for x in st_chaos["players"] if x["id"] == cp)
        self.assertEqual(len(cp_obj["powers"]), 2)
        cp_obj["powers"] = ["loaded_dice"]
        st_chaos, _ = perform_action(st_chaos, tok_chaos[cp], "use_power", {"power_id": "loaded_dice", "value": 4})
        st_chaos, _ = perform_action(st_chaos, tok_chaos[cp], "roll", rng=FixedRNG([1]))
        self.assertEqual(cp_obj["position"], 4)

        st_auc, tok_auc = self._make_started_game(3, mode="all_in_auction")
        a1, a2, a3 = st_auc["turn_order"]
        st_auc, _ = perform_action(st_auc, tok_auc[a1], "roll", rng=FixedRNG([1]))
        self.assertEqual(st_auc["phase"], "cash_auction")
        st_auc, _ = perform_action(st_auc, tok_auc[a2], "bid", {"amount": 60})
        st_auc, _ = perform_action(st_auc, tok_auc[a1], "pass_bid")
        st_auc, _ = perform_action(st_auc, tok_auc[a3], "pass_bid")
        self.assertEqual(st_auc["properties"]["1"]["owner"], a2)

        st_turbo, _ = self._make_started_game(3, mode="turbo_blitz")
        for pl in st_turbo["players"]:
            owned = [k for k, v in st_turbo["properties"].items() if v["owner"] == pl["id"]]
            self.assertEqual(len(owned), 2)

    def test_full_six_bot_game_completes_cleanly(self):
        state, host_auth = create_room_state("BOTS06", "Host", mode="turbo_blitz")
        for _ in range(5):
            state, _ = manage_bots(state, host_auth["token"], "add")
        state["players"][0]["is_bot"] = True
        state, _ = start_game(state, host_auth["token"], rng=random.Random(7))

        t = time.time()
        rng = random.Random(99)
        for _ in range(900):
            if state["status"] == "finished":
                break
            t += 3.0
            tick_room(state, now=t, rng=rng)
        self.assertEqual(state["status"], "finished")
        self.assertIsNotNone(state["winner_id"])

        view = serialize_for_player(state, host_auth["token"])
        self.assertIn("recent_moves", view)
        self.assertIn("recent_deltas", view)
        for pl in view["players"]:
            self.assertNotIn("token", pl)


class TestFlaskAPIAndStorage(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmp.name, "test.db")
        self.app = create_app(db_path=self.db_path)
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def test_six_player_api_flow_houses_and_wsgi(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/api/health").status_code, 200)
        cfg = self.client.get("/api/config").get_json()
        self.assertEqual(len(cfg["board"]), 28)
        self.assertEqual(cfg["board_size"], 28)
        self.assertEqual(cfg["corners"], {"start": 0, "jail": 7, "auction": 14, "chance": 21})
        self.assertEqual(len(cfg["game_modes"]), 6)

        r_create = self.client.post("/api/rooms", json={"name": "Alice", "mode": "classic"})
        self.assertEqual(r_create.status_code, 201)
        d_create = r_create.get_json()
        code = d_create["code"]
        host_tok = d_create["token"]

        tokens = [host_tok]
        for idx in range(2, 7):
            rj = self.client.post(f"/api/rooms/{code}/join", json={"name": f"Joueur{idx}"})
            self.assertEqual(rj.status_code, 200)
            tokens.append(rj.get_json()["token"])

        r7 = self.client.post(f"/api/rooms/{code}/join", json={"name": "Joueur7"})
        self.assertEqual(r7.status_code, 400)

        # Activer build_without_monopoly pour tester l'achat de maisons en direct via l'API
        rs = self.client.post(
            f"/api/rooms/{code}/settings",
            headers={"X-Player-Token": host_tok},
            json={"mode": "turbo_blitz", "apply_preset": True},
        )
        self.assertEqual(rs.status_code, 200)
        rs2 = self.client.post(
            f"/api/rooms/{code}/settings",
            headers={"X-Player-Token": host_tok},
            json={"mode": "turbo_blitz", "rules": {"build_without_monopoly": True}, "apply_preset": False},
        )
        self.assertEqual(rs2.status_code, 200)

        rstart = self.client.post(f"/api/rooms/{code}/start", headers={"X-Player-Token": host_tok}, json={})
        self.assertEqual(rstart.status_code, 200)
        st = rstart.get_json()["state"]
        self.assertEqual(st["status"], "playing")

        # Trouver le joueur courant et sa première ville de départ, puis acheter 3 maisons via API
        cur_id = st["current_player_id"]
        cur_idx = next(i for i, p in enumerate(st["players"]) if p["id"] == cur_id)
        cur_tok = tokens[cur_idx]
        owned_city = next(
            int(k)
            for k, v in st["properties"].items()
            if v["owner"] == cur_id and cfg["board"][int(k)]["type"] == "city"
        )
        for lvl in range(1, 4):
            rb = self.client.post(
                f"/api/rooms/{code}/action",
                headers={"X-Player-Token": cur_tok},
                json={"action": "build", "payload": {"space_index": owned_city}},
            )
            self.assertEqual(rb.status_code, 200)
            self.assertEqual(rb.get_json()["state"]["properties"][str(owned_city)]["buildings"], lvl)

        rb4 = self.client.post(
            f"/api/rooms/{code}/action",
            headers={"X-Player-Token": cur_tok},
            json={"action": "build", "payload": {"space_index": owned_city}},
        )
        self.assertEqual(rb4.status_code, 400)

        # Polling optimisé unchanged
        latest_v = rb.get_json()["state"]["version"]
        rpoll = self.client.get(f"/api/rooms/{code}/state?since={latest_v}&token={host_tok}")
        self.assertTrue(rpoll.get_json()["unchanged"])

        rc = self.client.post(
            f"/api/rooms/{code}/chat",
            headers={"X-Player-Token": tokens[1]},
            json={"text": "Bonne chance !"},
        )
        self.assertEqual(rc.status_code, 200)
        self.assertEqual(rc.get_json()["state"]["chat"][-1]["text"], "Bonne chance !")

        import wsgi
        self.assertIsNotNone(wsgi.application)

    def test_storage_optimistic_locking(self):
        st = RoomStorage(db_path=self.db_path)
        state, _ = create_room_state("LOCK01", "Alice")
        st.create_room("LOCK01", state)
        saved, _ = st.mutate_room("LOCK01", lambda s: (s, True))
        self.assertEqual(saved["version"], 2)


if __name__ == "__main__":
    unittest.main()
