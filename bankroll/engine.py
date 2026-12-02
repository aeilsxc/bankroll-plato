"""Moteur de jeu complet Bankroll (fidèle à Plato + 6 modes innovants + Bots IA)."""

from __future__ import annotations

import copy
import random
import secrets
import time

from bankroll.board import (
    AUCTION_INDEX,
    AVATARS,
    BOARD_SPACES,
    CHANCE_CARDS,
    CHANCE_INDEX,
    GAME_MODES,
    GROUP_MEMBERS,
    JAIL_INDEX,
    MARKET_EVENTS,
    PLAYER_COLORS,
    POWER_CARDS,
    START_INDEX,
    sanitize_rules,
)

BOT_NAMES = ["Bot Atlas", "Bot Vega", "Bot Nova", "Bot Orion", "Bot Zephyr"]
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


class GameError(Exception):
    """Erreur métier renvoyée proprement au client."""


def generate_room_code(length: int = 6) -> str:
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(length))


def _now() -> float:
    return time.time()


def _next_seq(state: dict) -> int:
    seq = int(state.get("next_event_seq", 1))
    state["next_event_seq"] = seq + 1
    return seq


def _record_move(
    state: dict,
    player_id: str,
    from_pos: int,
    to_pos: int,
    steps: int,
    passed_start: bool,
    teleport: bool = False,
    trigger: str = "roll",
) -> None:
    move = {
        "seq": _next_seq(state),
        "player_id": player_id,
        "from": int(from_pos),
        "to": int(to_pos),
        "steps": int(steps),
        "passed_start": bool(passed_start),
        "teleport": bool(teleport),
        "trigger": trigger,
    }
    state["last_move"] = move
    moves = state.setdefault("recent_moves", [])
    moves.append(move)
    if len(moves) > 6:
        del moves[: len(moves) - 6]


def _record_delta(state: dict, player_id: str, amount: int, space_index: int) -> None:
    if amount == 0:
        return
    deltas = state.setdefault("recent_deltas", [])
    deltas.append(
        {
            "seq": _next_seq(state),
            "player_id": player_id,
            "amount": int(amount),
            "space_index": int(space_index),
        }
    )
    if len(deltas) > 8:
        del deltas[: len(deltas) - 8]


def _add_log(state: dict, text: str, kind: str = "info") -> None:
    logs = state.setdefault("logs", [])
    logs.append(
        {
            "id": state.get("next_log_id", 1),
            "round": state.get("round", 1),
            "text": text,
            "kind": kind,
            "ts": round(_now(), 2),
        }
    )
    state["next_log_id"] = state.get("next_log_id", 1) + 1
    if len(logs) > 80:
        del logs[: len(logs) - 80]


def _get_player(state: dict, player_id: str | None) -> dict | None:
    if not player_id:
        return None
    for p in state["players"]:
        if p["id"] == player_id:
            return p
    return None


def _get_player_by_token(state: dict, token: str | None) -> dict | None:
    if not token:
        return None
    for p in state["players"]:
        if p.get("token") == token:
            return p
    return None


def _active_players(state: dict) -> list[dict]:
    return [p for p in state["players"] if not p.get("bankrupt")]


def _current_player(state: dict) -> dict | None:
    order = state.get("turn_order", [])
    if not order:
        return None
    idx = state.get("turn_index", 0) % len(order)
    return _get_player(state, order[idx])


def _owns_full_group(state: dict, player_id: str, group: str) -> bool:
    members = GROUP_MEMBERS.get(group, [])
    if not members:
        return False
    props = state["properties"]
    return all(props.get(str(idx), {}).get("owner") == player_id for idx in members)


def _count_public_owned(state: dict, player_id: str) -> int:
    props = state["properties"]
    count = 0
    for sp in BOARD_SPACES:
        if sp["type"] == "public":
            if props.get(str(sp["index"]), {}).get("owner") == player_id:
                count += 1
    return count


def _player_property_indices(state: dict, player_id: str) -> list[int]:
    out = []
    for k, v in state["properties"].items():
        if v.get("owner") == player_id:
            out.append(int(k))
    return sorted(out)


def calc_property_invested_value(state: dict, space_index: int) -> int:
    sp = BOARD_SPACES[space_index]
    if sp["type"] not in ("city", "public"):
        return 0
    prop = state["properties"].get(str(space_index), {})
    buildings = int(prop.get("buildings", 0))
    return int(sp["price"] + buildings * sp.get("build_cost", 0))


def calc_net_worth(state: dict, player: dict) -> int:
    if player.get("bankrupt"):
        return 0
    total = int(player["cash"])
    pid = player["id"]
    for k, prop in state["properties"].items():
        if prop.get("owner") == pid:
            total += calc_property_invested_value(state, int(k))
    return total


def calc_build_cost(state: dict, space_index: int) -> int:
    sp = BOARD_SPACES[space_index]
    base = int(sp.get("build_cost", 0))
    ev = state.get("market_event")
    if ev and ev.get("build_discount"):
        base = max(10, int(round(base * (1.0 - float(ev["build_discount"])))))
    return base


def calc_rent(state: dict, space_index: int) -> int:
    sp = BOARD_SPACES[space_index]
    prop = state["properties"].get(str(space_index), {})
    owner_id = prop.get("owner")
    if not owner_id:
        return 0
    owner = _get_player(state, owner_id)
    if not owner or owner.get("bankrupt"):
        return 0
    rules = state["rules"]
    if owner.get("jail_turns", 0) > 0 and not rules.get("jail_rent_collection", True):
        return 0

    if sp["type"] == "public":
        count = max(1, _count_public_owned(state, owner_id))
        rent = int(sp["base_rent"]) * count
        ev = state.get("market_event")
        if ev and ev.get("public_mult", 1.0) != 1.0:
            rent = int(round(rent * float(ev["public_mult"])))
    elif sp["type"] == "city":
        buildings = int(prop.get("buildings", 0))
        rents = sp["rents"]
        if buildings > 0:
            rent = int(rents[min(buildings + 1, len(rents) - 1)])
        elif _owns_full_group(state, owner_id, sp["group"]):
            rent = int(rents[1])
        else:
            rent = int(rents[0])

        ev = state.get("market_event")
        if ev:
            if ev.get("boom_group") == sp["group"]:
                rent = int(round(rent * 1.5))
            elif ev.get("crash_group") == sp["group"]:
                rent = max(10, int(round(rent * 0.7)))
        if prop.get("boost_turns", 0) > 0:
            rent *= 2
    else:
        return 0

    infl = float(state.get("inflation_multiplier", 1.0))
    if infl > 1.0:
        rent = int(round(rent * infl))
    return max(0, rent)


def create_room_state(
    code: str,
    host_name: str,
    avatar: str | None = None,
    color: str | None = None,
    mode: str = "classic",
) -> tuple[dict, dict]:
    """Initialise l'état complet d'une nouvelle salle en mode lobby."""
    clean_name = _clean_player_name(host_name, "Hôte")
    rules = sanitize_rules({"mode": mode}, apply_mode_preset=True)
    av = avatar if any(a["id"] == avatar for a in AVATARS) else AVATARS[0]["id"]
    col = color if any(c["id"] == color for c in PLAYER_COLORS) else PLAYER_COLORS[0]["id"]

    host_id = "p1"
    host_token = secrets.token_urlsafe(24)
    host = _make_player(host_id, clean_name, av, col, is_bot=False, token=host_token)

    state = {
        "code": code,
        "status": "lobby",
        "phase": "lobby",
        "host_id": host_id,
        "rules": rules,
        "players": [host],
        "turn_order": [],
        "turn_index": 0,
        "round": 1,
        "properties": _initial_properties_map(),
        "chance_deck": [],
        "jackpot": 0,
        "inflation_multiplier": 1.0,
        "market_event": None,
        "last_dice": None,
        "last_move": None,
        "recent_moves": [],
        "recent_deltas": [],
        "last_chance": None,
        "consecutive_sixes": 0,
        "extra_roll_pending": False,
        "pending_action": None,
        "pending_trade": None,
        "turn_deadline": None,
        "bot_next_action_at": None,
        "winner_id": None,
        "win_reason": None,
        "logs": [],
        "chat": [],
        "next_log_id": 1,
        "next_event_seq": 1,
        "next_player_seq": 2,
        "created_at": _now(),
        "updated_at": _now(),
        "version": 1,
    }
    _add_log(state, f"{clean_name} a créé la salle {code} ({GAME_MODES[rules['mode']]['name']}).", "system")
    return state, {"player_id": host_id, "token": host_token}


def _initial_properties_map() -> dict:
    props = {}
    for sp in BOARD_SPACES:
        if sp["type"] in ("city", "public"):
            props[str(sp["index"])] = {
                "owner": None,
                "buildings": 0,
                "shield": False,
                "boost_turns": 0,
            }
    return props


def _clean_player_name(name: str | None, fallback: str) -> str:
    txt = (name or "").strip()
    if not txt:
        txt = fallback
    return txt[:20]


def _make_player(
    pid: str,
    name: str,
    avatar: str,
    color: str,
    is_bot: bool,
    token: str | None,
) -> dict:
    return {
        "id": pid,
        "name": name,
        "avatar": avatar,
        "color": color,
        "is_bot": is_bot,
        "token": token,
        "cash": 0,
        "position": START_INDEX,
        "jail_turns": 0,
        "bankrupt": False,
        "powers": [],
        "loaded_dice_value": None,
        "rent_shield": False,
        "stats": {
            "rent_paid": 0,
            "rent_received": 0,
            "properties_bought": 0,
            "auctions_won": 0,
        },
    }


def _pick_free_avatar_and_color(state: dict, preferred_av: str | None, preferred_col: str | None) -> tuple[str, str]:
    used_av = {p["avatar"] for p in state["players"]}
    used_col = {p["color"] for p in state["players"]}

    av = preferred_av if (preferred_av and any(a["id"] == preferred_av for a in AVATARS) and preferred_av not in used_av) else None
    if not av:
        for a in AVATARS:
            if a["id"] not in used_av:
                av = a["id"]
                break
        av = av or AVATARS[len(state["players"]) % len(AVATARS)]["id"]

    col = preferred_col if (preferred_col and any(c["id"] == preferred_col for c in PLAYER_COLORS) and preferred_col not in used_col) else None
    if not col:
        for c in PLAYER_COLORS:
            if c["id"] not in used_col:
                col = c["id"]
                break
        col = col or PLAYER_COLORS[len(state["players"]) % len(PLAYER_COLORS)]["id"]

    return av, col


def join_room(
    state: dict,
    name: str,
    avatar: str | None = None,
    color: str | None = None,
    existing_token: str | None = None,
) -> tuple[dict, dict]:
    if existing_token:
        existing = _get_player_by_token(state, existing_token)
        if existing:
            return state, {"player_id": existing["id"], "token": existing_token, "rejoined": True}

    if state["status"] != "lobby":
        raise GameError("La partie a déjà commencé.")
    max_p = int(state["rules"].get("max_players", 6))
    if len(state["players"]) >= max_p:
        raise GameError(f"La salle est complète ({max_p}/{max_p} joueurs).")

    clean = _clean_player_name(name, f"Joueur {len(state['players']) + 1}")
    existing_names = {p["name"].lower() for p in state["players"]}
    if clean.lower() in existing_names:
        clean = f"{clean[:16]}#{state['next_player_seq']}"

    av, col = _pick_free_avatar_and_color(state, avatar, color)
    pid = f"p{state['next_player_seq']}"
    state["next_player_seq"] += 1
    token = secrets.token_urlsafe(24)
    player = _make_player(pid, clean, av, col, is_bot=False, token=token)
    state["players"].append(player)
    _add_log(state, f"{clean} a rejoint la salle.", "system")
    return state, {"player_id": pid, "token": token, "rejoined": False}


def update_settings(state: dict, token: str, payload: dict) -> tuple[dict, dict]:
    actor = _get_player_by_token(state, token)
    if not actor or actor["id"] != state["host_id"]:
        raise GameError("Seul l'hôte peut modifier les règles.")
    if state["status"] != "lobby":
        raise GameError("Impossible de modifier les règles une fois la partie lancée.")

    current_mode = state["rules"]["mode"]
    incoming_mode = str(payload.get("mode", current_mode))
    apply_preset = bool(payload.get("apply_preset")) or (incoming_mode != current_mode and "rules" not in payload)

    merged = copy.deepcopy(state["rules"])
    if isinstance(payload.get("rules"), dict):
        merged.update(payload["rules"])
    merged["mode"] = incoming_mode
    new_rules = sanitize_rules(merged, apply_mode_preset=apply_preset)

    if new_rules["max_players"] < len(state["players"]):
        raise GameError(f"Impossible de limiter à {new_rules['max_players']} joueurs : {len(state['players'])} sont déjà présents.")

    state["rules"] = new_rules
    _add_log(
        state,
        f"Règles mises à jour : mode {GAME_MODES[new_rules['mode']]['name']}.",
        "system",
    )
    return state, {"rules": new_rules}


def manage_bots(state: dict, token: str, op: str, bot_id: str | None = None) -> tuple[dict, dict]:
    actor = _get_player_by_token(state, token)
    if not actor or actor["id"] != state["host_id"]:
        raise GameError("Seul l'hôte peut gérer les bots.")
    if state["status"] != "lobby":
        raise GameError("Impossible de modifier les bots après le lancement.")

    if op == "add":
        max_p = int(state["rules"].get("max_players", 6))
        if len(state["players"]) >= max_p:
            raise GameError(f"Salle complète ({max_p}/{max_p}).")
        used_names = {p["name"] for p in state["players"]}
        bname = next((b for b in BOT_NAMES if b not in used_names), f"Bot #{state['next_player_seq']}")
        av, col = _pick_free_avatar_and_color(state, None, None)
        pid = f"p{state['next_player_seq']}"
        state["next_player_seq"] += 1
        bot = _make_player(pid, bname, av, col, is_bot=True, token=None)
        state["players"].append(bot)
        _add_log(state, f"{bname} (IA) a été ajouté à la table.", "system")
        return state, {"bot_id": pid}

    if op == "remove":
        target = _get_player(state, bot_id)
        if not target or not target.get("is_bot"):
            raise GameError("Bot introuvable.")
        state["players"] = [p for p in state["players"] if p["id"] != bot_id]
        _add_log(state, f"{target['name']} a été retiré de la salle.", "system")
        return state, {"removed": bot_id}

    if op == "kick":
        target = _get_player(state, bot_id)
        if not target or target["id"] == state["host_id"]:
            raise GameError("Impossible d'exclure ce joueur.")
        state["players"] = [p for p in state["players"] if p["id"] != bot_id]
        _add_log(state, f"{target['name']} a été exclu de la salle.", "system")
        return state, {"kicked": bot_id}

    raise GameError("Opération invalide.")


def start_game(state: dict, token: str, rng: random.Random | None = None) -> tuple[dict, dict]:
    actor = _get_player_by_token(state, token)
    if not actor or actor["id"] != state["host_id"]:
        raise GameError("Seul l'hôte peut lancer la partie.")
    if state["status"] != "lobby":
        raise GameError("La partie est déjà lancée.")

    rules = state["rules"]
    min_p = int(rules.get("min_players_to_start", 3))
    if len(state["players"]) < min_p:
        raise GameError(f"Il faut au moins {min_p} joueurs pour démarrer (ajoutez des amis ou des Bots IA).")

    r = rng or random
    order = [p["id"] for p in state["players"]]
    r.shuffle(order)

    base_cash = int(rules.get("starting_cash", 1000))
    order_bonus = bool(rules.get("turn_order_bonus", True))

    state["properties"] = _initial_properties_map()
    for rank, pid in enumerate(order):
        p = _get_player(state, pid)
        p["cash"] = base_cash + (rank * 100 if order_bonus else 0)
        p["position"] = START_INDEX
        p["jail_turns"] = 0
        p["bankrupt"] = False
        p["powers"] = []
        p["loaded_dice_value"] = None
        p["rent_shield"] = False

    starter_count = int(rules.get("starter_properties", 0))
    if starter_count > 0:
        pool = [
            sp["index"]
            for sp in BOARD_SPACES
            if (sp["type"] == "city" and sp["price"] <= 300) or sp["type"] == "public"
        ]
        r.shuffle(pool)
        for _ in range(starter_count):
            for pid in order:
                if not pool:
                    break
                idx = pool.pop()
                state["properties"][str(idx)]["owner"] = pid

    if rules.get("chaos_powers"):
        power_keys = list(POWER_CARDS.keys())
        for pid in order:
            p = _get_player(state, pid)
            p["powers"] = [r.choice(power_keys), r.choice(power_keys)]

    deck = [c["id"] for c in CHANCE_CARDS]
    r.shuffle(deck)
    state["chance_deck"] = deck

    state["status"] = "playing"
    state["phase"] = "roll"
    state["turn_order"] = order
    state["turn_index"] = 0
    state["round"] = 1
    state["jackpot"] = 0
    state["inflation_multiplier"] = 1.0
    state["market_event"] = None
    state["last_dice"] = None
    state["last_move"] = None
    state["recent_moves"] = []
    state["recent_deltas"] = []
    state["last_chance"] = None
    state["consecutive_sixes"] = 0
    state["extra_roll_pending"] = False
    state["pending_action"] = None
    state["pending_trade"] = None
    state["winner_id"] = None
    state["win_reason"] = None

    if rules.get("dynamic_market"):
        _roll_market_event(state, r)

    first = _current_player(state)
    _schedule_timers(state, _now())
    _add_log(
        state,
        f"La partie démarre ({GAME_MODES[rules['mode']]['name']}) ! Ordre tiré au sort : premier tour pour {first['name']}.",
        "system",
    )
    return state, {"started": True}


def restart_to_lobby(state: dict, token: str) -> tuple[dict, dict]:
    actor = _get_player_by_token(state, token)
    if not actor or actor["id"] != state["host_id"]:
        raise GameError("Seul l'hôte peut réinitialiser la salle.")
    if state["status"] != "finished":
        raise GameError("La partie doit être terminée pour revenir au salon.")

    state["status"] = "lobby"
    state["phase"] = "lobby"
    state["properties"] = _initial_properties_map()
    state["turn_order"] = []
    state["turn_index"] = 0
    state["round"] = 1
    state["jackpot"] = 0
    state["inflation_multiplier"] = 1.0
    state["market_event"] = None
    state["last_dice"] = None
    state["last_move"] = None
    state["recent_moves"] = []
    state["recent_deltas"] = []
    state["last_chance"] = None
    state["pending_action"] = None
    state["pending_trade"] = None
    state["turn_deadline"] = None
    state["bot_next_action_at"] = None
    state["winner_id"] = None
    state["win_reason"] = None
    for p in state["players"]:
        p["cash"] = 0
        p["position"] = START_INDEX
        p["jail_turns"] = 0
        p["bankrupt"] = False
        p["powers"] = []
        p["loaded_dice_value"] = None
        p["rent_shield"] = False
        p["stats"] = {"rent_paid": 0, "rent_received": 0, "properties_bought": 0, "auctions_won": 0}
    _add_log(state, "Retour au salon pour une nouvelle manche !", "system")
    return state, {"restarted": True}


def _roll_market_event(state: dict, rng=None) -> None:
    r = rng or random
    prev_id = state["market_event"]["id"] if state.get("market_event") else None
    candidates = [e for e in MARKET_EVENTS if e["id"] != prev_id] or MARKET_EVENTS
    ev = copy.deepcopy(r.choice(candidates))
    state["market_event"] = ev
    _add_log(state, f"📈 Bourse Dynamique : {ev['title']} — {ev['description']}", "market")


def _schedule_timers(state: dict, now: float) -> None:
    if state["status"] != "playing":
        state["turn_deadline"] = None
        state["bot_next_action_at"] = None
        return

    phase = state["phase"]
    pa = state.get("pending_action")

    if phase == "cash_auction" and pa:
        if not pa.get("deadline"):
            pa["deadline"] = now + 15.0
    elif phase == "swap_auction" and pa and pa.get("stage") == "collect_offers":
        if not pa.get("deadline"):
            pa["deadline"] = now + 18.0
    else:
        timer_sec = int(state["rules"].get("turn_timer_seconds", 0))
        if timer_sec > 0:
            state["turn_deadline"] = now + timer_sec
        else:
            state["turn_deadline"] = None

    just_rolled = bool(state.pop("_just_rolled", False))
    if _needs_bot_step(state):
        delay = 2.8 if just_rolled else 1.5
        state["bot_next_action_at"] = now + delay
    else:
        state["bot_next_action_at"] = None


def _needs_bot_step(state: dict) -> bool:
    if state["status"] != "playing":
        return False
    phase = state["phase"]
    pa = state.get("pending_action")
    pt = state.get("pending_trade")

    if pt:
        target = _get_player(state, pt["to_id"])
        if target and target.get("is_bot"):
            return True

    if phase == "cash_auction" and pa:
        for pid in pa.get("eligible", []):
            if pid not in pa.get("passed", []) and pid != pa.get("highest_bidder"):
                p = _get_player(state, pid)
                if p and p.get("is_bot"):
                    return True
        return False

    if phase == "swap_auction" and pa and pa.get("stage") == "collect_offers":
        for pid in pa.get("eligible_bidders", []):
            if pid not in pa.get("responded", []):
                p = _get_player(state, pid)
                if p and p.get("is_bot"):
                    return True
        return False

    cur = _current_player(state)
    return bool(cur and cur.get("is_bot") and not cur.get("bankrupt"))


def add_chat_message(state: dict, token: str, text: str) -> tuple[dict, dict]:
    player = _get_player_by_token(state, token)
    if not player:
        raise GameError("Joueur non reconnu.")
    clean = (text or "").strip()
    if not clean:
        raise GameError("Message vide.")
    clean = clean[:180]
    chat = state.setdefault("chat", [])
    msg = {
        "id": state.get("next_log_id", 1),
        "player_id": player["id"],
        "name": player["name"],
        "color": player["color"],
        "text": clean,
        "ts": round(_now(), 2),
    }
    state["next_log_id"] = state.get("next_log_id", 1) + 1
    chat.append(msg)
    if len(chat) > 60:
        del chat[: len(chat) - 60]
    return state, {"message": msg}


def perform_action(
    state: dict,
    token: str,
    action: str,
    payload: dict | None = None,
    rng: random.Random | None = None,
) -> tuple[dict, dict]:
    """Point d'entrée unique pour toutes les actions de jeu d'un joueur."""
    payload = payload or {}
    player = _get_player_by_token(state, token)
    if not player:
        raise GameError("Session invalide pour cette salle.")

    if action == "leave":
        return _handle_leave(state, player)

    if state["status"] != "playing":
        raise GameError("La partie n'est pas en cours.")

    if player.get("bankrupt"):
        raise GameError("Vous êtes en faillite.")

    r = rng or random
    now = _now()

    if action == "respond_trade":
        res = _handle_respond_trade(state, player, payload)
        _check_win_conditions(state)
        _schedule_timers(state, now)
        return state, res

    if action == "swap_offer":
        res = _handle_swap_offer(state, player, payload)
        _check_win_conditions(state)
        _schedule_timers(state, now)
        return state, res

    if action in ("bid", "pass_bid"):
        res = _handle_cash_bid(state, player, action, payload)
        _check_win_conditions(state)
        _schedule_timers(state, now)
        return state, res

    cur = _current_player(state)
    if not cur or cur["id"] != player["id"]:
        raise GameError("Ce n'est pas votre tour.")

    phase = state["phase"]

    if action == "build":
        res = _handle_build(state, player, payload)
    elif action == "sell":
        res = _handle_sell(state, player, payload)
    elif action == "buy_shield":
        res = _handle_buy_shield(state, player, payload)
    elif action == "propose_trade":
        res = _handle_propose_trade(state, player, payload)
    elif action == "use_power":
        res = _handle_use_power(state, player, payload, r)
    elif action == "pay_jail":
        res = _handle_pay_jail(state, player)
    elif action == "wait_jail":
        res = _handle_wait_jail(state, player)
    elif action == "roll":
        res = _handle_roll(state, player, r)
    elif action == "buy":
        res = _handle_buy(state, player)
    elif action == "decline":
        res = _handle_decline(state, player)
    elif action == "takeover":
        res = _handle_takeover(state, player)
    elif action == "skip_takeover":
        res = _handle_skip_takeover(state, player)
    elif action == "swap_select":
        res = _handle_swap_select(state, player, payload)
    elif action == "swap_accept":
        res = _handle_swap_accept(state, player, payload)
    elif action == "swap_cancel":
        res = _handle_swap_cancel(state, player)
    elif action == "declare_bankruptcy":
        if phase != "debt_recovery":
            raise GameError("Action réservée au recouvrement de dette.")
        _bankrupt_player(state, player, "a déclaré faillite")
        res = {"bankrupt": True}
    elif action == "end_turn":
        if phase != "end_turn":
            raise GameError("Vous devez d'abord terminer l'action en cours.")
        _advance_turn(state, r)
        res = {"ended_turn": True}
    else:
        raise GameError(f"Action inconnue : {action}")

    _check_win_conditions(state)
    _schedule_timers(state, now)
    return state, res


def _handle_leave(state: dict, player: dict) -> tuple[dict, dict]:
    if state["status"] == "lobby":
        if player["id"] == state["host_id"] and len(state["players"]) > 1:
            remaining = [p for p in state["players"] if p["id"] != player["id"]]
            new_host = next((p for p in remaining if not p.get("is_bot")), remaining[0])
            state["host_id"] = new_host["id"]
        state["players"] = [p for p in state["players"] if p["id"] != player["id"]]
        _add_log(state, f"{player['name']} a quitté la salle.", "system")
        return state, {"left": True}

    if state["status"] == "playing" and not player.get("bankrupt"):
        was_current = _current_player(state) and _current_player(state)["id"] == player["id"]
        _bankrupt_player(state, player, "a abandonné la partie")
        if was_current and state["status"] == "playing":
            _advance_turn(state)
        _check_win_conditions(state)
        _schedule_timers(state, _now())
        return state, {"left": True}

    return state, {"left": True}


def _handle_build(state: dict, player: dict, payload: dict) -> dict:
    if state["phase"] not in ("roll", "end_turn"):
        raise GameError("Impossible de construire pendant cette phase.")
    idx = int(payload.get("space_index", -1))
    if idx < 0 or idx >= len(BOARD_SPACES):
        raise GameError("Case invalide.")
    sp = BOARD_SPACES[idx]
    if sp["type"] != "city":
        raise GameError("Seules les villes peuvent recevoir des bâtiments.")

    prop = state["properties"][str(idx)]
    if prop["owner"] != player["id"]:
        raise GameError("Vous ne possédez pas cette ville.")
    if not state["rules"].get("build_without_monopoly", False):
        if not _owns_full_group(state, player["id"], sp["group"]):
            raise GameError("Vous devez posséder toutes les villes de cette couleur pour construire.")
    if prop["buildings"] >= 3:
        raise GameError("Maximum de 3 bâtiments déjà atteint sur cette ville.")

    cost = calc_build_cost(state, idx)
    if player["cash"] < cost:
        raise GameError(f"Trésorerie insuffisante (${cost} requis).")

    player["cash"] -= cost
    prop["buildings"] += 1
    _record_delta(state, player["id"], -cost, idx)
    _add_log(state, f"🏗️ {player['name']} construit le bâtiment #{prop['buildings']} à {sp['name']} (-${cost}).", "build")
    return {"built": idx, "buildings": prop["buildings"]}


def _handle_sell(state: dict, player: dict, payload: dict) -> dict:
    if state["phase"] not in ("roll", "end_turn", "debt_recovery"):
        raise GameError("Impossible de vendre pendant cette phase.")
    idx = int(payload.get("space_index", -1))
    if idx < 0 or idx >= len(BOARD_SPACES):
        raise GameError("Case invalide.")
    sp = BOARD_SPACES[idx]
    if sp["type"] not in ("city", "public"):
        raise GameError("Cette case n'est pas une propriété vendable.")

    prop = state["properties"][str(idx)]
    if prop["owner"] != player["id"]:
        raise GameError("Vous ne possédez pas cette propriété.")

    invested = calc_property_invested_value(state, idx)
    refund = int(round(invested * 0.8))

    player["cash"] += refund
    prop["owner"] = None
    prop["buildings"] = 0
    prop["shield"] = False
    prop["boost_turns"] = 0
    _record_delta(state, player["id"], refund, idx)
    _add_log(state, f"💰 {player['name']} vend {sp['name']} à la banque pour +${refund} (80%).", "sell")

    if state["phase"] == "debt_recovery":
        debt_limit = int(state["rules"].get("debt_limit", -500))
        if player["cash"] >= debt_limit:
            _add_log(state, f"{player['name']} a régularisé sa dette (${player['cash']}).", "system")
            _finish_landing_step(state, player)
        elif not _player_property_indices(state, player["id"]):
            _bankrupt_player(state, player, "n'a plus aucun bien pour couvrir sa dette")

    return {"sold": idx, "refund": refund}


def _handle_buy_shield(state: dict, player: dict, payload: dict) -> dict:
    if not state["rules"].get("hostile_takeover"):
        raise GameError("Les boucliers Anti-OPA ne sont disponibles qu'en mode OPA Hostile.")
    if state["phase"] not in ("roll", "end_turn"):
        raise GameError("Action impossible dans cette phase.")
    idx = int(payload.get("space_index", -1))
    if idx < 0 or idx >= len(BOARD_SPACES) or BOARD_SPACES[idx]["type"] != "city":
        raise GameError("Ville invalide.")
    prop = state["properties"][str(idx)]
    if prop["owner"] != player["id"]:
        raise GameError("Vous ne possédez pas cette ville.")
    if prop.get("shield"):
        raise GameError("Cette ville est déjà protégée.")

    cost = int(round(BOARD_SPACES[idx]["price"] * 0.30))
    if player["cash"] < cost:
        raise GameError(f"Il faut ${cost} pour activer le bouclier.")
    player["cash"] -= cost
    prop["shield"] = True
    _record_delta(state, player["id"], -cost, idx)
    _add_log(state, f"🛡️ {player['name']} protège {BOARD_SPACES[idx]['name']} avec un Bouclier Anti-OPA (-${cost}).", "power")
    return {"shielded": idx}


def _handle_propose_trade(state: dict, player: dict, payload: dict) -> dict:
    if not state["rules"].get("free_trading", True):
        raise GameError("Les échanges libres sont désactivés dans cette partie.")
    if state["phase"] not in ("roll", "end_turn"):
        raise GameError("Terminez votre action en cours avant de proposer un échange.")
    if state.get("pending_trade"):
        raise GameError("Un échange est déjà en attente de réponse.")

    to_id = payload.get("to_id")
    target = _get_player(state, to_id)
    if not target or target["id"] == player["id"] or target.get("bankrupt"):
        raise GameError("Destinataire d'échange invalide.")

    offer_props = [int(x) for x in payload.get("offer_props", [])]
    request_props = [int(x) for x in payload.get("request_props", [])]
    offer_cash = max(0, int(payload.get("offer_cash", 0)))
    request_cash = max(0, int(payload.get("request_cash", 0)))

    if not offer_props and not request_props and offer_cash == 0 and request_cash == 0:
        raise GameError("L'échange ne peut pas être vide.")
    if player["cash"] < offer_cash:
        raise GameError("Vous n'avez pas assez de cash pour cette offre.")
    if target["cash"] < request_cash:
        raise GameError(f"{target['name']} n'a pas assez de cash.")

    for idx in offer_props:
        if state["properties"].get(str(idx), {}).get("owner") != player["id"]:
            raise GameError("Vous ne possédez pas toutes les propriétés proposées.")
    for idx in request_props:
        if state["properties"].get(str(idx), {}).get("owner") != target["id"]:
            raise GameError(f"{target['name']} ne possède pas toutes les propriétés demandées.")

    state["pending_trade"] = {
        "from_id": player["id"],
        "to_id": target["id"],
        "offer_props": offer_props,
        "request_props": request_props,
        "offer_cash": offer_cash,
        "request_cash": request_cash,
    }
    _add_log(state, f"🤝 {player['name']} propose un échange à {target['name']}.", "trade")
    return {"trade_proposed": True}


def _handle_respond_trade(state: dict, player: dict, payload: dict) -> dict:
    pt = state.get("pending_trade")
    if not pt:
        raise GameError("Aucun échange en attente.")
    if pt["to_id"] != player["id"] and pt["from_id"] != player["id"]:
        raise GameError("Cet échange ne vous concerne pas.")

    accept = bool(payload.get("accept"))
    proposer = _get_player(state, pt["from_id"])
    target = _get_player(state, pt["to_id"])

    if player["id"] == pt["from_id"] and not accept:
        state["pending_trade"] = None
        _add_log(state, f"{player['name']} a annulé sa proposition d'échange.", "trade")
        return {"trade_cancelled": True}

    if player["id"] != pt["to_id"]:
        raise GameError("Seul le destinataire peut accepter l'échange.")

    state["pending_trade"] = None
    if not accept:
        _add_log(state, f"❌ {player['name']} a refusé l'échange de {proposer['name']}.", "trade")
        return {"trade_accepted": False}

    if (
        not proposer
        or proposer.get("bankrupt")
        or proposer["cash"] < pt["offer_cash"]
        or target["cash"] < pt["request_cash"]
        or any(state["properties"].get(str(i), {}).get("owner") != proposer["id"] for i in pt["offer_props"])
        or any(state["properties"].get(str(i), {}).get("owner") != target["id"] for i in pt["request_props"])
    ):
        raise GameError("Les conditions de l'échange ne sont plus valides.")

    proposer["cash"] += pt["request_cash"] - pt["offer_cash"]
    target["cash"] += pt["offer_cash"] - pt["request_cash"]
    for i in pt["offer_props"]:
        state["properties"][str(i)]["owner"] = target["id"]
    for i in pt["request_props"]:
        state["properties"][str(i)]["owner"] = proposer["id"]

    _add_log(state, f"✅ Échange conclu entre {proposer['name']} et {target['name']} !", "trade")
    return {"trade_accepted": True}


def _handle_use_power(state: dict, player: dict, payload: dict, rng: random.Random) -> dict:
    if not state["rules"].get("chaos_powers"):
        raise GameError("Les Cartes Pouvoir sont réservées au mode Chaos & Pouvoirs.")
    if state["phase"] != "roll":
        raise GameError("Les Cartes Pouvoir se jouent avant de lancer le dé.")
    power_id = payload.get("power_id")
    if power_id not in player.get("powers", []):
        raise GameError("Vous ne possédez pas cette Carte Pouvoir.")

    if power_id == "loaded_dice":
        val = int(payload.get("value", 0))
        if val < 1 or val > 6:
            raise GameError("Choisissez une valeur entre 1 et 6.")
        player["loaded_dice_value"] = val
        player["powers"].remove(power_id)
        _add_log(state, f"🎲 {player['name']} active Dé Pipé (prochain dé = {val}) !", "power")
        return {"power": power_id, "value": val}

    if power_id == "rent_shield":
        player["rent_shield"] = True
        player["powers"].remove(power_id)
        _add_log(state, f"🛡️ {player['name']} active un Bouclier Loyer !", "power")
        return {"power": power_id}

    if power_id == "sabotage":
        idx = int(payload.get("space_index", -1))
        if idx < 0 or idx >= len(BOARD_SPACES) or BOARD_SPACES[idx]["type"] != "city":
            raise GameError("Cible de sabotage invalide.")
        prop = state["properties"][str(idx)]
        if not prop["owner"] or prop["owner"] == player["id"] or prop["buildings"] <= 0:
            raise GameError("Choisissez une ville adverse possédant au moins 1 bâtiment.")
        prop["buildings"] -= 1
        player["powers"].remove(power_id)
        owner = _get_player(state, prop["owner"])
        _add_log(
            state,
            f"💣 {player['name']} sabote {BOARD_SPACES[idx]['name']} ({owner['name']}) : -1 bâtiment !",
            "power",
        )
        return {"power": power_id, "space_index": idx}

    if power_id == "express_flight":
        idx = int(payload.get("space_index", -1))
        if idx < 0 or idx >= len(BOARD_SPACES):
            raise GameError("Destination invalide.")
        sp = BOARD_SPACES[idx]
        valid = sp["type"] == "auction" or (
            sp["type"] in ("city", "public") and state["properties"][str(idx)]["owner"] is None
        )
        if not valid:
            raise GameError("Vol Express cible uniquement une propriété libre ou les Enchères.")
        player["powers"].remove(power_id)
        if player.get("jail_turns", 0) > 0:
            player["jail_turns"] = 0
        _add_log(state, f"🛩️ {player['name']} utilise Vol Express vers {sp['name']} !", "power")
        _move_player_to(state, player, idx, collect_start=False, rng=rng, trigger="power")
        return {"power": power_id, "target": idx}

    if power_id == "tax_audit":
        others = [p for p in _active_players(state) if p["id"] != player["id"] and p["cash"] > 0]
        if not others:
            raise GameError("Aucun adversaire solvable à auditer.")
        richest = max(others, key=lambda p: p["cash"])
        taken = min(350, max(30, int(round(richest["cash"] * 0.15))))
        richest["cash"] -= taken
        player["cash"] += taken
        player["powers"].remove(power_id)
        _record_delta(state, richest["id"], -taken, richest["position"])
        _record_delta(state, player["id"], taken, player["position"])
        _add_log(
            state,
            f"⚖️ {player['name']} lance un Audit Fiscal sur {richest['name']} et récupère ${taken} !",
            "power",
        )
        return {"power": power_id, "amount": taken}

    if power_id == "rent_boost":
        idx = int(payload.get("space_index", -1))
        if idx < 0 or idx >= len(BOARD_SPACES) or BOARD_SPACES[idx]["type"] != "city":
            raise GameError("Ville invalide.")
        prop = state["properties"][str(idx)]
        if prop["owner"] != player["id"]:
            raise GameError("Choisissez une de vos propres villes.")
        prop["boost_turns"] = 2
        player["powers"].remove(power_id)
        _add_log(state, f"📈 {player['name']} déclenche un Boom Privé sur {BOARD_SPACES[idx]['name']} (loyer ×2 pendant 2 tours) !", "power")
        return {"power": power_id, "space_index": idx}

    raise GameError("Carte Pouvoir inconnue.")


def _handle_pay_jail(state: dict, player: dict) -> dict:
    if state["phase"] != "roll":
        raise GameError("Vous ne pouvez payer la caution qu'au début de votre tour.")
    if player.get("jail_turns", 0) <= 0:
        raise GameError("Vous n'êtes pas en prison.")
    bail = 150
    debt_limit = int(state["rules"].get("debt_limit", -500))
    if player["cash"] - bail < debt_limit:
        raise GameError("Fonds insuffisants pour payer la caution de $150.")
    player["cash"] -= bail
    player["jail_turns"] = 0
    if state["rules"].get("tax_jackpot"):
        state["jackpot"] += bail
    _record_delta(state, player["id"], -bail, JAIL_INDEX)
    _add_log(state, f"🔓 {player['name']} paie la caution de $150 et sort de Prison.", "jail")
    return {"freed": True}


def _handle_wait_jail(state: dict, player: dict) -> dict:
    if state["phase"] != "roll":
        raise GameError("Action invalide.")
    if player.get("jail_turns", 0) <= 0:
        raise GameError("Vous n'êtes pas en prison.")
    player["jail_turns"] -= 1
    if player["jail_turns"] == 0:
        _add_log(state, f"🔓 {player['name']} a purgé sa peine et sera libre au prochain tour.", "jail")
    else:
        _add_log(state, f"🔒 {player['name']} reste en Prison ({player['jail_turns']} tour(s) restant(s)).", "jail")
    state["extra_roll_pending"] = False
    state["consecutive_sixes"] = 0
    state["phase"] = "end_turn"
    return {"jail_turns": player["jail_turns"]}


def _handle_roll(state: dict, player: dict, rng: random.Random) -> dict:
    if state["phase"] != "roll":
        raise GameError("Vous ne pouvez pas lancer le dé maintenant.")
    if player.get("jail_turns", 0) > 0:
        raise GameError("Vous êtes en prison : payez la caution ($150) ou attendez votre tour.")

    dice_mode = state["rules"].get("dice_mode", "one_die")
    if player.get("loaded_dice_value") is not None:
        d1 = int(player["loaded_dice_value"])
        player["loaded_dice_value"] = None
        dice = [d1] if dice_mode == "one_die" else [d1, rng.randint(1, 6)]
    else:
        dice = [rng.randint(1, 6)] if dice_mode == "one_die" else [rng.randint(1, 6), rng.randint(1, 6)]

    total = sum(dice)
    is_bonus_roll = (dice[0] == 6) if dice_mode == "one_die" else (dice[0] == dice[1])
    state["last_dice"] = {
        "seq": _next_seq(state),
        "values": dice,
        "total": total,
        "bonus": is_bonus_roll,
        "player_id": player["id"],
    }

    if is_bonus_roll:
        state["consecutive_sixes"] += 1
        if state["rules"].get("triple_six_jail", True) and state["consecutive_sixes"] >= 3:
            state["consecutive_sixes"] = 0
            state["extra_roll_pending"] = False
            _send_to_jail(state, player, "3 lancers bonus consécutifs")
            return {"dice": dice, "jailed": True}
        state["extra_roll_pending"] = True
    else:
        state["consecutive_sixes"] = 0
        state["extra_roll_pending"] = False

    old_pos = int(player["position"])
    new_pos = (old_pos + total) % len(BOARD_SPACES)
    passed_start = old_pos + total >= len(BOARD_SPACES)
    player["position"] = new_pos
    state["_just_rolled"] = True
    _record_move(state, player["id"], old_pos, new_pos, total, passed_start, teleport=False, trigger="roll")

    bonus_txt = " (Rejoue !)" if is_bonus_roll else ""
    _add_log(state, f"🎲 {player['name']} lance {dice} → arrive sur {BOARD_SPACES[new_pos]['name']}{bonus_txt}.", "dice")

    if passed_start:
        _grant_salary(state, player, exact=(new_pos == START_INDEX), rng=rng)

    _resolve_landing(state, player, new_pos, rng)
    return {"dice": dice, "position": new_pos}


def _grant_salary(state: dict, player: dict, exact: bool, rng: random.Random) -> None:
    sal = int(state["rules"].get("salary", 200))
    if exact and state["rules"].get("exact_start_double", False):
        sal *= 2
    player["cash"] += sal
    _record_delta(state, player["id"], sal, START_INDEX)
    _add_log(state, f"💵 {player['name']} passe le Départ et reçoit +${sal}.", "cash")
    if state["rules"].get("chaos_powers") and len(player["powers"]) < 3:
        new_p = rng.choice(list(POWER_CARDS.keys()))
        player["powers"].append(new_p)
        _add_log(state, f"⚡ {player['name']} pioche une Carte Pouvoir au passage Départ !", "power")


def _send_to_jail(state: dict, player: dict, reason: str, trigger: str = "jail") -> None:
    old_pos = int(player["position"])
    player["position"] = JAIL_INDEX
    player["jail_turns"] = 3
    state["extra_roll_pending"] = False
    state["consecutive_sixes"] = 0
    state["pending_action"] = None
    state["phase"] = "end_turn"
    _record_move(state, player["id"], old_pos, JAIL_INDEX, 0, False, teleport=True, trigger=trigger)
    _add_log(state, f"🚓 {player['name']} est envoyé en Prison ({reason}) pour 3 tours !", "jail")


def _move_player_to(
    state: dict,
    player: dict,
    target: int,
    collect_start: bool,
    rng: random.Random,
    trigger: str = "chance",
) -> None:
    old_pos = int(player["position"])
    passed_start = collect_start and target <= old_pos and target != old_pos
    player["position"] = target
    steps = (target - old_pos) % len(BOARD_SPACES)
    _record_move(
        state,
        player["id"],
        old_pos,
        target,
        steps,
        passed_start or (collect_start and target == START_INDEX),
        teleport=True,
        trigger=trigger,
    )
    if passed_start or (collect_start and target == START_INDEX):
        _grant_salary(state, player, exact=(target == START_INDEX), rng=rng)
    _resolve_landing(state, player, target, rng)


def _resolve_landing(state: dict, player: dict, pos: int, rng: random.Random) -> None:
    sp = BOARD_SPACES[pos]
    stype = sp["type"]

    if stype == "start":
        if state["rules"].get("tax_jackpot") and state["jackpot"] > 0:
            won = state["jackpot"]
            state["jackpot"] = 0
            player["cash"] += won
            _record_delta(state, player["id"], won, START_INDEX)
            _add_log(state, f"🎰 {player['name']} remporte toute la Cagnotte sur le Départ : +${won} !", "cash")
        _finish_landing_step(state, player)
        return

    if stype == "jail":
        _send_to_jail(state, player, "atterrissage en Prison")
        return

    if stype == "chance":
        _draw_and_apply_chance(state, player, rng)
        return

    if stype == "auction":
        _start_swap_auction(state, player)
        return

    if stype in ("city", "public"):
        prop = state["properties"][str(pos)]
        owner_id = prop["owner"]
        if owner_id is None:
            if state["rules"].get("all_in_auction"):
                _start_cash_auction(state, pos, exclude_player_id=None)
            elif player["cash"] >= sp["price"]:
                state["phase"] = "buy_decision"
                state["pending_action"] = {"type": "buy", "space_index": pos, "price": sp["price"]}
            elif state["rules"].get("auction_on_decline"):
                _start_cash_auction(state, pos, exclude_player_id=None)
            else:
                _add_log(state, f"{player['name']} n'a pas les ${sp['price']} pour acheter {sp['name']}.", "info")
                _finish_landing_step(state, player)
            return

        if owner_id == player["id"]:
            _finish_landing_step(state, player)
            return

        owner = _get_player(state, owner_id)
        if player.get("rent_shield"):
            player["rent_shield"] = False
            _add_log(state, f"🛡️ Le Bouclier Loyer de {player['name']} annule le loyer dû à {owner['name']} !", "power")
            _maybe_offer_takeover(state, player, pos)
            return

        rent = calc_rent(state, pos)
        if rent > 0:
            _add_log(state, f"💸 {player['name']} paie ${rent} de loyer à {owner['name']} ({sp['name']}).", "rent")
            _charge_player(state, player, rent, creditor=owner, post_takeover_pos=pos)
        else:
            _add_log(state, f"🔒 {owner['name']} est en prison : loyer dispensé sur {sp['name']}.", "jail")
            _maybe_offer_takeover(state, player, pos)


def _charge_player(
    state: dict,
    player: dict,
    amount: int,
    creditor: dict | None,
    post_takeover_pos: int | None = None,
) -> None:
    player["cash"] -= amount
    _record_delta(state, player["id"], -amount, player["position"])
    if creditor is not None:
        creditor["cash"] += amount
        player["stats"]["rent_paid"] += amount
        creditor["stats"]["rent_received"] += amount
        _record_delta(state, creditor["id"], amount, player["position"])

    debt_limit = int(state["rules"].get("debt_limit", -500))
    if player["cash"] < debt_limit:
        if _player_property_indices(state, player["id"]):
            state["phase"] = "debt_recovery"
            state["pending_action"] = {"type": "debt_recovery", "required_cash": debt_limit}
            _add_log(
                state,
                f"⚠️ {player['name']} dépasse le découvert (${player['cash']} < ${debt_limit}) et doit vendre des biens !",
                "alert",
            )
            return
        _bankrupt_player(state, player, "est en faillite")
        return

    if post_takeover_pos is not None:
        _maybe_offer_takeover(state, player, post_takeover_pos)
    else:
        _finish_landing_step(state, player)


def _maybe_offer_takeover(state: dict, player: dict, pos: int) -> None:
    if not state["rules"].get("hostile_takeover"):
        _finish_landing_step(state, player)
        return
    sp = BOARD_SPACES[pos]
    if sp["type"] != "city":
        _finish_landing_step(state, player)
        return
    prop = state["properties"][str(pos)]
    if not prop["owner"] or prop["owner"] == player["id"] or prop.get("shield"):
        _finish_landing_step(state, player)
        return

    val = calc_property_invested_value(state, pos)
    mult = 2.0 if prop["buildings"] > 0 else 1.5
    cost = int(round(val * mult))
    if player["cash"] >= cost:
        state["phase"] = "takeover_decision"
        state["pending_action"] = {
            "type": "takeover",
            "space_index": pos,
            "cost": cost,
            "owner_id": prop["owner"],
        }
        return
    _finish_landing_step(state, player)


def _finish_landing_step(state: dict, player: dict) -> None:
    if state["status"] != "playing" or player.get("bankrupt"):
        return
    state["pending_action"] = None
    if state.get("extra_roll_pending") and player.get("jail_turns", 0) == 0:
        state["extra_roll_pending"] = False
        state["phase"] = "roll"
        _add_log(state, f"✨ {player['name']} rejoue grâce à son lancer bonus !", "dice")
    else:
        state["extra_roll_pending"] = False
        state["phase"] = "end_turn"


def _handle_buy(state: dict, player: dict) -> dict:
    if state["phase"] != "buy_decision" or not state.get("pending_action"):
        raise GameError("Aucun achat en cours.")
    idx = int(state["pending_action"]["space_index"])
    sp = BOARD_SPACES[idx]
    price = int(sp["price"])
    if player["cash"] < price:
        raise GameError("Trésorerie insuffisante.")
    if state["properties"][str(idx)]["owner"] is not None:
        raise GameError("Cette propriété appartient déjà à quelqu'un.")

    player["cash"] -= price
    state["properties"][str(idx)]["owner"] = player["id"]
    player["stats"]["properties_bought"] += 1
    _record_delta(state, player["id"], -price, idx)
    _add_log(state, f"🏠 {player['name']} achète {sp['name']} pour ${price}.", "buy")
    _finish_landing_step(state, player)
    return {"bought": idx}


def _handle_decline(state: dict, player: dict) -> dict:
    if state["phase"] != "buy_decision" or not state.get("pending_action"):
        raise GameError("Aucun achat en cours.")
    idx = int(state["pending_action"]["space_index"])
    sp = BOARD_SPACES[idx]
    _add_log(state, f"{player['name']} passe son tour d'achat sur {sp['name']}.", "info")
    if state["rules"].get("auction_on_decline"):
        _start_cash_auction(state, idx, exclude_player_id=player["id"])
    else:
        _finish_landing_step(state, player)
    return {"declined": idx}


def _handle_takeover(state: dict, player: dict) -> dict:
    if state["phase"] != "takeover_decision" or not state.get("pending_action"):
        raise GameError("Aucune OPA en cours.")
    pa = state["pending_action"]
    idx = int(pa["space_index"])
    cost = int(pa["cost"])
    prop = state["properties"][str(idx)]
    seller = _get_player(state, prop["owner"])
    if player["cash"] < cost:
        raise GameError("Fonds insuffisants pour lancer l'OPA.")

    player["cash"] -= cost
    _record_delta(state, player["id"], -cost, idx)
    if seller and not seller.get("bankrupt"):
        seller["cash"] += cost
        _record_delta(state, seller["id"], cost, idx)
    prop["owner"] = player["id"]
    _add_log(
        state,
        f"🦈 OPA HOSTILE ! {player['name']} rachète de force {BOARD_SPACES[idx]['name']} à {seller['name']} pour ${cost} !",
        "power",
    )
    _finish_landing_step(state, player)
    return {"takeover": idx}


def _handle_skip_takeover(state: dict, player: dict) -> dict:
    if state["phase"] != "takeover_decision":
        raise GameError("Aucune OPA en cours.")
    _finish_landing_step(state, player)
    return {"skipped_takeover": True}


def _start_swap_auction(state: dict, player: dict) -> None:
    own_props = _player_property_indices(state, player["id"])
    other_with_props = [
        p["id"]
        for p in _active_players(state)
        if p["id"] != player["id"] and _player_property_indices(state, p["id"])
    ]
    if not own_props or not other_with_props:
        _add_log(state, f"🔨 {player['name']} arrive aux Enchères, mais aucun échange n'est possible.", "info")
        _finish_landing_step(state, player)
        return

    state["phase"] = "swap_auction"
    state["pending_action"] = {
        "type": "swap_auction",
        "stage": "choose_property",
        "initiator_id": player["id"],
        "offered_space": None,
        "eligible_bidders": other_with_props,
        "offers": {},
        "responded": [],
        "deadline": None,
    }
    _add_log(state, f"🔨 {player['name']} arrive aux Enchères et peut proposer une propriété à échanger (+$100 bonus) !", "auction")


def _handle_swap_select(state: dict, player: dict, payload: dict) -> dict:
    pa = state.get("pending_action")
    if state["phase"] != "swap_auction" or not pa or pa.get("stage") != "choose_property":
        raise GameError("Phase d'enchères invalide.")
    idx = int(payload.get("space_index", -1))
    if state["properties"].get(str(idx), {}).get("owner") != player["id"]:
        raise GameError("Choisissez une propriété qui vous appartient.")

    pa["offered_space"] = idx
    pa["stage"] = "collect_offers"
    pa["deadline"] = _now() + 18.0
    _add_log(state, f"🔨 {player['name']} met {BOARD_SPACES[idx]['name']} aux enchères d'échange !", "auction")
    return {"offered_space": idx}


def _handle_swap_offer(state: dict, player: dict, payload: dict) -> dict:
    pa = state.get("pending_action")
    if state["phase"] != "swap_auction" or not pa or pa.get("stage") != "collect_offers":
        raise GameError("Aucune enchère d'échange en attente d'offres.")
    pid = player["id"]
    if pid not in pa["eligible_bidders"] or pid in pa["responded"]:
        raise GameError("Vous ne pouvez pas soumettre d'offre pour cette enchère.")

    passed = bool(payload.get("pass")) or payload.get("space_index") is None
    if not passed:
        idx = int(payload["space_index"])
        if state["properties"].get(str(idx), {}).get("owner") != pid:
            raise GameError("Vous devez proposer l'une de vos propriétés.")
        pa["offers"][pid] = idx
        _add_log(state, f"🤝 {player['name']} propose {BOARD_SPACES[idx]['name']} en échange.", "auction")
    else:
        _add_log(state, f"{player['name']} passe son tour sur l'échange.", "info")

    pa["responded"].append(pid)
    _maybe_finalize_swap_collection(state)
    return {"responded": True}


def _maybe_finalize_swap_collection(state: dict) -> None:
    pa = state.get("pending_action")
    if not pa or pa.get("type") != "swap_auction" or pa.get("stage") != "collect_offers":
        return
    if len(pa["responded"]) >= len(pa["eligible_bidders"]):
        initiator = _get_player(state, pa["initiator_id"])
        if pa["offers"]:
            pa["stage"] = "choose_offer"
            pa["deadline"] = None
        else:
            _add_log(state, "🔨 Aucune offre reçue : l'enchère d'échange est clôturée.", "auction")
            _finish_landing_step(state, initiator)


def _handle_swap_accept(state: dict, player: dict, payload: dict) -> dict:
    pa = state.get("pending_action")
    if state["phase"] != "swap_auction" or not pa or pa.get("stage") != "choose_offer":
        raise GameError("Aucune offre à accepter.")
    partner_id = payload.get("player_id")
    if partner_id not in pa["offers"]:
        raise GameError("Offre invalide.")

    my_idx = int(pa["offered_space"])
    their_idx = int(pa["offers"][partner_id])
    partner = _get_player(state, partner_id)

    state["properties"][str(my_idx)]["owner"] = partner_id
    state["properties"][str(their_idx)]["owner"] = player["id"]

    player["cash"] += 100
    partner["cash"] += 100
    _record_delta(state, player["id"], 100, AUCTION_INDEX)
    _record_delta(state, partner["id"], 100, AUCTION_INDEX)
    _add_log(
        state,
        f"🎉 Échange validé : {player['name']} ({BOARD_SPACES[my_idx]['name']}) ↔ {partner['name']} ({BOARD_SPACES[their_idx]['name']}) — +$100 chacun !",
        "auction",
    )
    _finish_landing_step(state, player)
    return {"swapped": [my_idx, their_idx]}


def _handle_swap_cancel(state: dict, player: dict) -> dict:
    pa = state.get("pending_action")
    if state["phase"] != "swap_auction" or not pa:
        raise GameError("Aucune enchère d'échange en cours.")
    _add_log(state, f"🔨 {player['name']} annule l'enchère d'échange.", "auction")
    _finish_landing_step(state, player)
    return {"cancelled": True}


def _start_cash_auction(state: dict, space_index: int, exclude_player_id: str | None) -> None:
    sp = BOARD_SPACES[space_index]
    min_open = max(20, sp["price"] // 2)
    eligible = [
        p["id"]
        for p in _active_players(state)
        if p["id"] != exclude_player_id and p["cash"] >= min_open
    ]
    if not eligible:
        _add_log(state, f"🔨 Enchère annulée sur {sp['name']} : aucun joueur solvable.", "auction")
        _finish_landing_step(state, _current_player(state))
        return

    state["phase"] = "cash_auction"
    state["pending_action"] = {
        "type": "cash_auction",
        "space_index": space_index,
        "min_opening_bid": min_open,
        "highest_bid": 0,
        "highest_bidder": None,
        "eligible": eligible,
        "passed": [],
        "deadline": _now() + 15.0,
    }
    _add_log(state, f"🔨 ENCHÈRE CASH sur {sp['name']} (mise d'ouverture ${min_open}) !", "auction")


def _handle_cash_bid(state: dict, player: dict, action: str, payload: dict) -> dict:
    pa = state.get("pending_action")
    if state["phase"] != "cash_auction" or not pa:
        raise GameError("Aucune enchère cash en cours.")
    pid = player["id"]
    if pid not in pa["eligible"]:
        raise GameError("Vous ne participez pas à cette enchère.")

    if action == "pass_bid":
        if pid == pa.get("highest_bidder"):
            raise GameError("Vous êtes déjà le meilleur enchérisseur.")
        if pid not in pa["passed"]:
            pa["passed"].append(pid)
            _add_log(state, f"{player['name']} se retire de l'enchère.", "info")
    else:
        amount = int(payload.get("amount", 0))
        min_req = pa["min_opening_bid"] if pa["highest_bidder"] is None else pa["highest_bid"] + 10
        if amount < min_req:
            raise GameError(f"Enchère minimale : ${min_req}.")
        if player["cash"] < amount:
            raise GameError("Vous n'avez pas assez de cash pour cette enchère.")
        pa["highest_bid"] = amount
        pa["highest_bidder"] = pid
        if pid in pa["passed"]:
            pa["passed"].remove(pid)
        pa["deadline"] = max(pa["deadline"], _now() + 8.0)
        _add_log(state, f"💵 {player['name']} enchérit ${amount} sur {BOARD_SPACES[pa['space_index']]['name']} !", "auction")

    _maybe_finalize_cash_auction(state)
    return {"highest_bid": pa["highest_bid"], "highest_bidder": pa["highest_bidder"]}


def _maybe_finalize_cash_auction(state: dict, force: bool = False) -> None:
    pa = state.get("pending_action")
    if not pa or pa.get("type") != "cash_auction":
        return

    remaining = [pid for pid in pa["eligible"] if pid not in pa["passed"]]
    won_early = pa["highest_bidder"] is not None and len(remaining) <= 1
    all_passed = pa["highest_bidder"] is None and len(remaining) == 0

    if not force and not won_early and not all_passed:
        return

    idx = int(pa["space_index"])
    sp = BOARD_SPACES[idx]
    winner_id = pa.get("highest_bidder")
    amount = int(pa.get("highest_bid", 0))
    cur = _current_player(state)

    if winner_id:
        winner = _get_player(state, winner_id)
        if winner and not winner.get("bankrupt") and winner["cash"] >= amount:
            winner["cash"] -= amount
            state["properties"][str(idx)]["owner"] = winner_id
            winner["stats"]["auctions_won"] += 1
            _record_delta(state, winner_id, -amount, idx)
            _add_log(state, f"🏆 {winner['name']} remporte {sp['name']} aux enchères pour ${amount} !", "auction")
        else:
            _add_log(state, f"🔨 Enchère annulée sur {sp['name']}.", "auction")
    else:
        _add_log(state, f"🔨 Personne n'a enchéri sur {sp['name']} : le terrain reste libre.", "auction")

    _finish_landing_step(state, cur)


def _draw_and_apply_chance(state: dict, player: dict, rng: random.Random) -> None:
    if not state.get("chance_deck"):
        deck = [c["id"] for c in CHANCE_CARDS]
        rng.shuffle(deck)
        state["chance_deck"] = deck
    cid = state["chance_deck"].pop(0)
    state["chance_deck"].append(cid)
    card = next(c for c in CHANCE_CARDS if c["id"] == cid)
    state["last_chance"] = {
        "seq": _next_seq(state),
        "player_id": player["id"],
        "card": card,
        "positive": bool(card.get("positive", True)),
    }
    _add_log(state, f"❓ Carte Chance ({player['name']}) : {card['title']} — {card['text']}", "chance")

    eff = card["effect"]
    if eff == "cash":
        amt = int(card["amount"])
        if amt >= 0:
            player["cash"] += amt
            _record_delta(state, player["id"], amt, player["position"])
            _finish_landing_step(state, player)
        else:
            if state["rules"].get("tax_jackpot"):
                state["jackpot"] += abs(amt)
            _charge_player(state, player, abs(amt), creditor=None)
        return

    if eff == "per_building":
        b_count = sum(
            state["properties"][str(i)]["buildings"]
            for i in _player_property_indices(state, player["id"])
        )
        cost = abs(int(card["amount"])) * b_count
        if cost > 0:
            if state["rules"].get("tax_jackpot"):
                state["jackpot"] += cost
            _charge_player(state, player, cost, creditor=None)
        else:
            _finish_landing_step(state, player)
        return

    if eff == "per_property":
        p_count = len(_player_property_indices(state, player["id"]))
        gain = int(card["amount"]) * p_count
        player["cash"] += gain
        _record_delta(state, player["id"], gain, player["position"])
        _finish_landing_step(state, player)
        return

    if eff == "from_players":
        amt = int(card["amount"])
        for other in list(_active_players(state)):
            if other["id"] == player["id"]:
                continue
            other["cash"] -= amt
            player["cash"] += amt
            _record_delta(state, other["id"], -amt, other["position"])
            _record_delta(state, player["id"], amt, player["position"])
            _auto_liquidate_non_active(state, other)
        _finish_landing_step(state, player)
        return

    if eff == "to_players":
        amt = int(card["amount"])
        others = [p for p in _active_players(state) if p["id"] != player["id"]]
        total = amt * len(others)
        for o in others:
            o["cash"] += amt
            _record_delta(state, o["id"], amt, o["position"])
        _charge_player(state, player, total, creditor=None)
        return

    if eff == "move_to":
        _move_player_to(state, player, int(card["target"]), collect_start=bool(card.get("collect_start")), rng=rng, trigger="chance")
        return

    if eff == "move_rel":
        delta = int(card["delta"])
        old_pos = int(player["position"])
        new_pos = (old_pos + delta) % len(BOARD_SPACES)
        passed = delta > 0 and old_pos + delta >= len(BOARD_SPACES)
        if passed:
            _grant_salary(state, player, exact=(new_pos == START_INDEX), rng=rng)
        player["position"] = new_pos
        _record_move(state, player["id"], old_pos, new_pos, delta, passed, teleport=(delta < 0), trigger="chance")
        _resolve_landing(state, player, new_pos, rng)
        return

    if eff == "jail":
        _send_to_jail(state, player, "Carte Chance", trigger="chance")
        return

    if eff == "rent_shield":
        player["rent_shield"] = True
        _finish_landing_step(state, player)


def _auto_liquidate_non_active(state: dict, player: dict) -> None:
    """Liquide automatiquement les biens d'un joueur passif s'il tombe sous la limite de dette."""
    debt_limit = int(state["rules"].get("debt_limit", -500))
    while player["cash"] < debt_limit:
        owned = _player_property_indices(state, player["id"])
        if not owned:
            _bankrupt_player(state, player, "n'a pas pu honorer une dette")
            return
        cheapest = min(owned, key=lambda idx: calc_property_invested_value(state, idx))
        refund = int(round(calc_property_invested_value(state, cheapest) * 0.8))
        player["cash"] += refund
        state["properties"][str(cheapest)]["owner"] = None
        state["properties"][str(cheapest)]["buildings"] = 0
        state["properties"][str(cheapest)]["shield"] = False
        _record_delta(state, player["id"], refund, cheapest)
        _add_log(
            state,
            f"💰 {player['name']} vend automatiquement {BOARD_SPACES[cheapest]['name']} (+${refund}) pour couvrir sa dette.",
            "sell",
        )


def _bankrupt_player(state: dict, player: dict, reason: str) -> None:
    if player.get("bankrupt"):
        return
    player["bankrupt"] = True
    player["cash"] = 0
    player["jail_turns"] = 0
    for prop in state["properties"].values():
        if prop.get("owner") == player["id"]:
            prop["owner"] = None
            prop["buildings"] = 0
            prop["shield"] = False
            prop["boost_turns"] = 0
    state["extra_roll_pending"] = False
    state["pending_action"] = None
    _add_log(state, f"💀 {player['name']} {reason} ! Ses propriétés retournent à la banque.", "alert")


def _advance_turn(state: dict, rng: random.Random | None = None) -> None:
    active = _active_players(state)
    if len(active) <= 1:
        _check_win_conditions(state)
        return

    cur = _current_player(state)
    if cur:
        for prop in state["properties"].values():
            if prop.get("owner") == cur["id"] and prop.get("boost_turns", 0) > 0:
                prop["boost_turns"] -= 1

    order = state["turn_order"]
    n = len(order)
    idx = state["turn_index"]
    wrapped = False
    for _ in range(n):
        idx = (idx + 1) % n
        if idx == 0:
            wrapped = True
        cand = _get_player(state, order[idx])
        if cand and not cand.get("bankrupt"):
            state["turn_index"] = idx
            break

    state["consecutive_sixes"] = 0
    state["extra_roll_pending"] = False
    state["pending_action"] = None
    state["phase"] = "roll"

    if wrapped:
        state["round"] += 1
        max_rounds = int(state["rules"].get("max_rounds", 0))
        if max_rounds > 0 and state["round"] > max_rounds:
            _finish_by_highest_net_worth(state, f"Limite de {max_rounds} tours atteinte")
            return
        if state["rules"].get("dynamic_market"):
            _roll_market_event(state, rng)
        if state["rules"].get("turbo_inflation") and state["round"] > 1 and (state["round"] - 1) % 3 == 0:
            state["inflation_multiplier"] = round(float(state.get("inflation_multiplier", 1.0)) + 0.25, 2)
            _add_log(
                state,
                f"🔥 INFLATION TURBO ! Tous les loyers passent à ×{state['inflation_multiplier']} !",
                "alert",
            )


def _check_win_conditions(state: dict) -> None:
    if state["status"] != "playing":
        return

    active = _active_players(state)
    if len(active) == 1:
        winner = active[0]
        state["status"] = "finished"
        state["phase"] = "finished"
        state["winner_id"] = winner["id"]
        state["win_reason"] = "Dernier joueur solvable !"
        _add_log(state, f"🏆 VICTOIRE de {winner['name']} (dernier survivant) !", "win")
        return
    if len(active) == 0:
        state["status"] = "finished"
        state["phase"] = "finished"
        return

    goal = int(state["rules"].get("win_goal", 0))
    if goal > 0:
        contenders = [(calc_net_worth(state, p), p) for p in active]
        contenders.sort(key=lambda item: item[0], reverse=True)
        best_nw, best_p = contenders[0]
        if best_nw >= goal:
            state["status"] = "finished"
            state["phase"] = "finished"
            state["winner_id"] = best_p["id"]
            state["win_reason"] = f"Objectif de valeur nette (${goal}) atteint (${best_nw}) !"
            _add_log(state, f"🏆 VICTOIRE de {best_p['name']} avec ${best_nw} de valeur nette !", "win")


def _finish_by_highest_net_worth(state: dict, reason: str) -> None:
    active = _active_players(state)
    if not active:
        state["status"] = "finished"
        state["phase"] = "finished"
        return
    best = max(active, key=lambda p: calc_net_worth(state, p))
    nw = calc_net_worth(state, best)
    state["status"] = "finished"
    state["phase"] = "finished"
    state["winner_id"] = best["id"]
    state["win_reason"] = f"{reason} — Plus haute valeur nette (${nw}) !"
    _add_log(state, f"🏆 VICTOIRE de {best['name']} ({state['win_reason']})", "win")


def needs_tick(state: dict, now: float | None = None) -> bool:
    """Indique rapidement sans écriture si tick_room doit muter la salle."""
    if state.get("status") != "playing":
        return False
    t = now if now is not None else _now()
    pa = state.get("pending_action")
    phase = state.get("phase")
    if phase == "cash_auction" and pa and pa.get("deadline") and t >= pa["deadline"]:
        return True
    if phase == "swap_auction" and pa and pa.get("stage") == "collect_offers" and pa.get("deadline") and t >= pa["deadline"]:
        return True
    if state.get("turn_deadline") and t >= state["turn_deadline"]:
        return True
    if state.get("bot_next_action_at") and t >= state["bot_next_action_at"]:
        return True
    return False


def tick_room(state: dict, now: float | None = None, rng: random.Random | None = None) -> bool:
    """Fait avancer paresseusement les timers et les Bots IA sans threads en arrière-plan."""
    if state["status"] != "playing":
        return False

    t = now if now is not None else _now()
    r = rng or random
    changed = False

    pa = state.get("pending_action")
    phase = state["phase"]

    if phase == "cash_auction" and pa and pa.get("deadline") and t >= pa["deadline"]:
        _maybe_finalize_cash_auction(state, force=True)
        changed = True
    elif phase == "swap_auction" and pa and pa.get("stage") == "collect_offers" and pa.get("deadline") and t >= pa["deadline"]:
        for pid in pa["eligible_bidders"]:
            if pid not in pa["responded"]:
                pa["responded"].append(pid)
        _maybe_finalize_swap_collection(state)
        changed = True
    elif state.get("turn_deadline") and t >= state["turn_deadline"]:
        cur = _current_player(state)
        if cur:
            _auto_step_player(state, cur, r, from_timeout=True)
            changed = True

    if state["status"] == "playing" and state.get("bot_next_action_at") and t >= state["bot_next_action_at"]:
        if _execute_one_bot_step(state, r):
            changed = True

    if changed:
        _check_win_conditions(state)
        _schedule_timers(state, t)
    return changed


def _execute_one_bot_step(state: dict, rng: random.Random) -> bool:
    pt = state.get("pending_trade")
    if pt:
        target = _get_player(state, pt["to_id"])
        if target and target.get("is_bot"):
            gain = pt["offer_cash"] + sum(calc_property_invested_value(state, i) for i in pt["offer_props"])
            loss = pt["request_cash"] + sum(calc_property_invested_value(state, i) for i in pt["request_props"])
            _handle_respond_trade(state, target, {"accept": gain >= loss})
            return True

    phase = state["phase"]
    pa = state.get("pending_action")

    if phase == "cash_auction" and pa:
        for pid in pa["eligible"]:
            if pid not in pa["passed"] and pid != pa["highest_bidder"]:
                bot = _get_player(state, pid)
                if bot and bot.get("is_bot"):
                    sp = BOARD_SPACES[pa["space_index"]]
                    max_willing = min(bot["cash"] - 100, int(sp["price"] * 1.15))
                    min_req = pa["min_opening_bid"] if pa["highest_bidder"] is None else pa["highest_bid"] + 10
                    if max_willing >= min_req:
                        _handle_cash_bid(state, bot, "bid", {"amount": min_req})
                    else:
                        _handle_cash_bid(state, bot, "pass_bid", {})
                    return True

    if phase == "swap_auction" and pa and pa.get("stage") == "collect_offers":
        for pid in pa["eligible_bidders"]:
            if pid not in pa["responded"]:
                bot = _get_player(state, pid)
                if bot and bot.get("is_bot"):
                    owned = _player_property_indices(state, pid)
                    offered_sp = BOARD_SPACES[pa["offered_space"]]
                    candidate = None
                    for idx in owned:
                        sp = BOARD_SPACES[idx]
                        if sp["type"] == "city" and _owns_full_group(state, pid, sp["group"]):
                            continue
                        if sp["price"] <= offered_sp["price"] + 60:
                            candidate = idx
                            break
                    if candidate is not None:
                        _handle_swap_offer(state, bot, {"space_index": candidate})
                    else:
                        _handle_swap_offer(state, bot, {"pass": True})
                    return True

    cur = _current_player(state)
    if cur and cur.get("is_bot") and not cur.get("bankrupt"):
        _auto_step_player(state, cur, rng, from_timeout=False)
        return True
    return False


def _auto_step_player(state: dict, player: dict, rng: random.Random, from_timeout: bool) -> None:
    phase = state["phase"]
    pa = state.get("pending_action")

    if phase == "roll":
        if player.get("jail_turns", 0) > 0:
            if not from_timeout and player["cash"] >= 450:
                _handle_pay_jail(state, player)
            else:
                _handle_wait_jail(state, player)
            return

        if not from_timeout and player.get("powers") and player.get("is_bot"):
            p0 = player["powers"][0]
            if p0 in ("rent_shield", "tax_audit"):
                try:
                    _handle_use_power(state, player, {"power_id": p0}, rng)
                    return
                except GameError:
                    pass

        _handle_roll(state, player, rng)
        return

    if phase == "buy_decision" and pa:
        price = int(pa["price"])
        if not from_timeout and player["cash"] >= price + 80:
            _handle_buy(state, player)
        else:
            _handle_decline(state, player)
        return

    if phase == "takeover_decision" and pa:
        cost = int(pa["cost"])
        if not from_timeout and player["cash"] >= cost + 250:
            _handle_takeover(state, player)
        else:
            _handle_skip_takeover(state, player)
        return

    if phase == "swap_auction" and pa:
        stage = pa.get("stage")
        if stage == "choose_property":
            owned = _player_property_indices(state, player["id"])
            if not from_timeout and owned:
                _handle_swap_select(state, player, {"space_index": owned[0]})
            else:
                _handle_swap_cancel(state, player)
        elif stage == "choose_offer":
            if pa["offers"]:
                best_partner = max(
                    pa["offers"].keys(),
                    key=lambda k: BOARD_SPACES[pa["offers"][k]]["price"],
                )
                _handle_swap_accept(state, player, {"player_id": best_partner})
            else:
                _handle_swap_cancel(state, player)
        return

    if phase == "debt_recovery":
        owned = _player_property_indices(state, player["id"])
        if owned:
            cheapest = min(owned, key=lambda i: calc_property_invested_value(state, i))
            _handle_sell(state, player, {"space_index": cheapest})
        else:
            _bankrupt_player(state, player, "est en faillite")
        return

    if phase == "end_turn":
        if not from_timeout and player.get("is_bot"):
            for idx in _player_property_indices(state, player["id"]):
                sp = BOARD_SPACES[idx]
                prop = state["properties"][str(idx)]
                if sp["type"] == "city" and prop["buildings"] < 3:
                    can_build = state["rules"].get("build_without_monopoly") or _owns_full_group(state, player["id"], sp["group"])
                    cost = calc_build_cost(state, idx)
                    if can_build and player["cash"] >= cost + 250:
                        _handle_build(state, player, {"space_index": idx})
                        return
        _advance_turn(state, rng)


def serialize_for_player(state: dict, viewer_token: str | None = None) -> dict:
    """Retourne une vue JSON sûre pour le client (tokens masqués, net worth calculé)."""
    viewer = _get_player_by_token(state, viewer_token)
    viewer_id = viewer["id"] if viewer else None
    cur = _current_player(state)

    players_out = []
    for p in state["players"]:
        is_self = p["id"] == viewer_id
        nw = calc_net_worth(state, p)
        players_out.append(
            {
                "id": p["id"],
                "name": p["name"],
                "avatar": p["avatar"],
                "color": p["color"],
                "is_bot": bool(p.get("is_bot")),
                "cash": int(p["cash"]),
                "net_worth": nw,
                "position": int(p["position"]),
                "jail_turns": int(p.get("jail_turns", 0)),
                "bankrupt": bool(p.get("bankrupt")),
                "rent_shield": bool(p.get("rent_shield")),
                "loaded_dice_value": p.get("loaded_dice_value") if is_self else None,
                "powers": list(p.get("powers", [])) if is_self else [],
                "power_count": len(p.get("powers", [])),
                "stats": p.get("stats", {}),
            }
        )

    props_out = {}
    for k, prop in state["properties"].items():
        idx = int(k)
        sp = BOARD_SPACES[idx]
        props_out[k] = {
            "owner": prop.get("owner"),
            "buildings": int(prop.get("buildings", 0)),
            "shield": bool(prop.get("shield")),
            "boost_turns": int(prop.get("boost_turns", 0)),
            "current_rent": calc_rent(state, idx) if prop.get("owner") else 0,
            "build_cost": calc_build_cost(state, idx) if sp["type"] == "city" else 0,
        }

    return {
        "code": state["code"],
        "version": int(state.get("version", 1)),
        "status": state["status"],
        "phase": state["phase"],
        "host_id": state["host_id"],
        "viewer_id": viewer_id,
        "current_player_id": cur["id"] if cur else None,
        "rules": state["rules"],
        "players": players_out,
        "turn_order": list(state.get("turn_order", [])),
        "turn_index": int(state.get("turn_index", 0)),
        "round": int(state.get("round", 1)),
        "properties": props_out,
        "jackpot": int(state.get("jackpot", 0)),
        "inflation_multiplier": float(state.get("inflation_multiplier", 1.0)),
        "market_event": state.get("market_event"),
        "last_dice": state.get("last_dice"),
        "last_move": state.get("last_move"),
        "recent_moves": state.get("recent_moves", []),
        "recent_deltas": state.get("recent_deltas", []),
        "last_chance": state.get("last_chance"),
        "extra_roll_pending": bool(state.get("extra_roll_pending")),
        "pending_action": state.get("pending_action"),
        "pending_trade": state.get("pending_trade"),
        "turn_deadline": state.get("turn_deadline"),
        "winner_id": state.get("winner_id"),
        "win_reason": state.get("win_reason"),
        "logs": state.get("logs", [])[-40:],
        "chat": state.get("chat", [])[-30:],
        "server_time": round(_now(), 2),
    }
