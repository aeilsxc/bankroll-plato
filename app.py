"""Application Flask Bankroll — Compatible WSGI PythonAnywhere (sans WebSockets)."""

from __future__ import annotations

import os
import time

from flask import Flask, jsonify, render_template, request

from bankroll.board import get_public_config
from bankroll.engine import (
    GameError,
    add_chat_message,
    create_room_state,
    generate_room_code,
    join_room,
    manage_bots,
    needs_tick,
    perform_action,
    restart_to_lobby,
    serialize_for_player,
    start_game,
    tick_room,
    update_settings,
)
from bankroll.storage import RoomConflictError, RoomNotFoundError, RoomStorage

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def create_app(db_path: str | None = None) -> Flask:
    app = Flask(
        __name__,
        template_folder=os.path.join(BASE_DIR, "templates"),
        static_folder=os.path.join(BASE_DIR, "static"),
    )
    storage = RoomStorage(db_path=db_path)

    def _token_from_request() -> str | None:
        tok = request.headers.get("X-Player-Token") or request.args.get("token")
        if not tok and request.is_json:
            body = request.get_json(silent=True) or {}
            tok = body.get("token")
        return tok

    def _norm_code(code: str) -> str:
        return (code or "").strip().upper()

    @app.errorhandler(GameError)
    def handle_game_error(err: GameError):
        return jsonify({"error": str(err)}), 400

    @app.errorhandler(RoomNotFoundError)
    def handle_not_found(err: RoomNotFoundError):
        return jsonify({"error": str(err)}), 404

    @app.errorhandler(RoomConflictError)
    def handle_conflict(err: RoomConflictError):
        return jsonify({"error": "Conflit temporaire, veuillez réessayer."}), 409

    @app.route("/")
    def index():
        return render_template("index.html", initial_room_code="")

    @app.route("/room/<code>")
    def room_page(code: str):
        return render_template("index.html", initial_room_code=_norm_code(code))

    @app.route("/api/health")
    def api_health():
        return jsonify({"ok": True, "ts": round(time.time(), 2)})

    @app.route("/api/config")
    def api_config():
        return jsonify(get_public_config())

    @app.route("/api/rooms", methods=["GET"])
    def api_list_rooms():
        return jsonify({"rooms": storage.list_public_rooms()})

    @app.route("/api/rooms", methods=["POST"])
    def api_create_room():
        data = request.get_json(silent=True) or {}
        host_name = data.get("name", "Hôte")
        avatar = data.get("avatar")
        color = data.get("color")
        mode = data.get("mode", "classic")

        for _ in range(8):
            code = generate_room_code()
            if storage.get_room_version(code) is None:
                state, auth = create_room_state(code, host_name, avatar=avatar, color=color, mode=mode)
                saved = storage.create_room(code, state)
                return (
                    jsonify(
                        {
                            "code": code,
                            "player_id": auth["player_id"],
                            "token": auth["token"],
                            "state": serialize_for_player(saved, auth["token"]),
                        }
                    ),
                    201,
                )
        return jsonify({"error": "Impossible de générer un code de salle."}), 500

    @app.route("/api/rooms/<code>/join", methods=["POST"])
    def api_join_room(code: str):
        code = _norm_code(code)
        data = request.get_json(silent=True) or {}
        name = data.get("name", "Joueur")
        avatar = data.get("avatar")
        color = data.get("color")
        existing_token = data.get("token")

        saved, auth = storage.mutate_room(
            code,
            lambda st: join_room(st, name, avatar=avatar, color=color, existing_token=existing_token),
        )
        return jsonify(
            {
                "code": code,
                "player_id": auth["player_id"],
                "token": auth["token"],
                "rejoined": auth["rejoined"],
                "state": serialize_for_player(saved, auth["token"]),
            }
        )

    @app.route("/api/rooms/<code>/state", methods=["GET"])
    def api_room_state(code: str):
        code = _norm_code(code)
        token = _token_from_request()
        since_raw = request.args.get("since")
        since = int(since_raw) if (since_raw and since_raw.isdigit()) else None

        loaded = storage.get_room_raw(code)
        if loaded is None:
            raise RoomNotFoundError("Salle introuvable.")
        version, state = loaded

        if needs_tick(state):
            def _tick_mutator(st: dict):
                changed = tick_room(st)
                return st, changed

            try:
                state, _ = storage.mutate_room(code, _tick_mutator, retries=4)
                version = state["version"]
            except RoomConflictError:
                loaded2 = storage.get_room_raw(code)
                if loaded2:
                    version, state = loaded2

        if since is not None and since == version:
            return jsonify({"unchanged": True, "version": version, "server_time": round(time.time(), 2)})

        return jsonify({"unchanged": False, "state": serialize_for_player(state, token)})

    @app.route("/api/rooms/<code>/settings", methods=["POST"])
    def api_update_settings(code: str):
        code = _norm_code(code)
        data = request.get_json(silent=True) or {}
        token = _token_from_request()
        if not token:
            raise GameError("Token manquant.")
        saved, res = storage.mutate_room(code, lambda st: update_settings(st, token, data))
        return jsonify({"ok": True, "result": res, "state": serialize_for_player(saved, token)})

    @app.route("/api/rooms/<code>/bots", methods=["POST"])
    def api_manage_bots(code: str):
        code = _norm_code(code)
        data = request.get_json(silent=True) or {}
        token = _token_from_request()
        if not token:
            raise GameError("Token manquant.")
        op = data.get("op", "add")
        bot_id = data.get("player_id")
        saved, res = storage.mutate_room(code, lambda st: manage_bots(st, token, op, bot_id))
        return jsonify({"ok": True, "result": res, "state": serialize_for_player(saved, token)})

    @app.route("/api/rooms/<code>/start", methods=["POST"])
    def api_start_game(code: str):
        code = _norm_code(code)
        token = _token_from_request()
        if not token:
            raise GameError("Token manquant.")
        saved, res = storage.mutate_room(code, lambda st: start_game(st, token))
        return jsonify({"ok": True, "result": res, "state": serialize_for_player(saved, token)})

    @app.route("/api/rooms/<code>/restart", methods=["POST"])
    def api_restart_room(code: str):
        code = _norm_code(code)
        token = _token_from_request()
        if not token:
            raise GameError("Token manquant.")
        saved, res = storage.mutate_room(code, lambda st: restart_to_lobby(st, token))
        return jsonify({"ok": True, "result": res, "state": serialize_for_player(saved, token)})

    @app.route("/api/rooms/<code>/action", methods=["POST"])
    def api_action(code: str):
        code = _norm_code(code)
        data = request.get_json(silent=True) or {}
        token = _token_from_request()
        if not token:
            raise GameError("Token manquant.")
        action = str(data.get("action", "")).strip()
        payload = data.get("payload") if isinstance(data.get("payload"), dict) else data
        saved, res = storage.mutate_room(code, lambda st: perform_action(st, token, action, payload))
        return jsonify({"ok": True, "result": res, "state": serialize_for_player(saved, token)})

    @app.route("/api/rooms/<code>/chat", methods=["POST"])
    def api_chat(code: str):
        code = _norm_code(code)
        data = request.get_json(silent=True) or {}
        token = _token_from_request()
        if not token:
            raise GameError("Token manquant.")
        text = data.get("text", "")
        saved, res = storage.mutate_room(code, lambda st: add_chat_message(st, token, text))
        return jsonify({"ok": True, "result": res, "state": serialize_for_player(saved, token)})

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5050")), debug=True)
