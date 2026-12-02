"""Définition du plateau 8x8 authentique Plato (28 cases, 1 seule Chance en coin), cartes et modes."""

from __future__ import annotations

import copy

BOARD_SIZE = 28
START_INDEX = 0
JAIL_INDEX = 7
AUCTION_INDEX = 14
CHANCE_INDEX = 21
NEW_YORK_INDEX = 27

AVATARS = [
    {"id": "crown", "emoji": "👑", "label": "Couronne"},
    {"id": "rocket", "emoji": "🚀", "label": "Fusée"},
    {"id": "diamond", "emoji": "💎", "label": "Diamant"},
    {"id": "fox", "emoji": "🦊", "label": "Renard"},
    {"id": "bolt", "emoji": "⚡", "label": "Éclair"},
    {"id": "star", "emoji": "⭐", "label": "Étoile"},
    {"id": "anchor", "emoji": "⚓", "label": "Ancre"},
    {"id": "dragon", "emoji": "🐉", "label": "Dragon"},
]

PLAYER_COLORS = [
    {"id": "emerald", "name": "Émeraude", "hex": "#30D158"},
    {"id": "amber", "name": "Ambre", "hex": "#FF9F0A"},
    {"id": "rose", "name": "Rubis", "hex": "#FF375F"},
    {"id": "sky", "name": "Azur", "hex": "#0A84FF"},
    {"id": "violet", "name": "Indigo", "hex": "#BF5AF2"},
    {"id": "coral", "name": "Cyan", "hex": "#32ADE6"},
]

COLOR_GROUPS = {
    "cyan": {"name": "Asie & Méditerranée", "hex": "#32ADE6", "text": "#FFFFFF"},
    "orange": {"name": "Émergentes", "hex": "#FF9F0A", "text": "#FFFFFF"},
    "rose": {"name": "Carrefours d'Orient", "hex": "#FF375F", "text": "#FFFFFF"},
    "red": {"name": "Capitales d'Europe", "hex": "#FF453A", "text": "#FFFFFF"},
    "yellow": {"name": "Mégapoles Pacifique", "hex": "#FFD60A", "text": "#1C1C1E"},
    "green": {"name": "Prestige Global", "hex": "#30D158", "text": "#FFFFFF"},
    "purple": {"name": "Métropoles Ultimes", "hex": "#BF5AF2", "text": "#FFFFFF"},
}

# Plateau 8x8 périmètre de 28 cases (index 0..27) — Sens horaire Plato :
# - Bas (ligne 8, col 8 -> 1) : 0 (Départ) .. 7 (Prison)
# - Gauche (col 1, ligne 7 -> 1) : 8 .. 14 (Enchères)
# - Haut (ligne 1, col 2 -> 8) : 15 .. 21 (Chance — unique case Chance en coin !)
# - Droite (col 8, ligne 2 -> 7) : 22 .. 27 (New York) -> retour sur 0
BOARD_SPACES = [
    {"index": 0, "type": "start", "name": "Départ", "subtitle": "Salaire +$200", "icon": "🏁"},
    {
        "index": 1,
        "type": "city",
        "name": "Bangkok",
        "group": "cyan",
        "flag": "🇹🇭",
        "price": 100,
        "build_cost": 60,
        "rents": [20, 40, 90, 180, 320],
    },
    {
        "index": 2,
        "type": "city",
        "name": "Le Caire",
        "group": "cyan",
        "flag": "🇪🇬",
        "price": 120,
        "build_cost": 70,
        "rents": [24, 48, 105, 210, 360],
    },
    {"index": 3, "type": "public", "name": "Gare Centrale", "icon": "🚆", "price": 150, "base_rent": 50},
    {
        "index": 4,
        "type": "city",
        "name": "Madrid",
        "group": "cyan",
        "flag": "🇪🇸",
        "price": 140,
        "build_cost": 80,
        "rents": [28, 56, 120, 240, 400],
    },
    {
        "index": 5,
        "type": "city",
        "name": "Rio",
        "group": "orange",
        "flag": "🇧🇷",
        "price": 160,
        "build_cost": 100,
        "rents": [32, 64, 140, 280, 450],
    },
    {
        "index": 6,
        "type": "city",
        "name": "Mexico",
        "group": "orange",
        "flag": "🇲🇽",
        "price": 170,
        "build_cost": 105,
        "rents": [34, 68, 148, 295, 470],
    },
    {"index": 7, "type": "jail", "name": "Prison", "subtitle": "3 tours ou $150", "icon": "🔒"},
    {
        "index": 8,
        "type": "city",
        "name": "Delhi",
        "group": "orange",
        "flag": "🇮🇳",
        "price": 180,
        "build_cost": 110,
        "rents": [36, 72, 155, 310, 490],
    },
    {
        "index": 9,
        "type": "city",
        "name": "Istanbul",
        "group": "rose",
        "flag": "🇹🇷",
        "price": 200,
        "build_cost": 120,
        "rents": [40, 80, 175, 340, 540],
    },
    {
        "index": 10,
        "type": "city",
        "name": "Athènes",
        "group": "rose",
        "flag": "🇬🇷",
        "price": 210,
        "build_cost": 130,
        "rents": [42, 84, 185, 360, 570],
    },
    {"index": 11, "type": "public", "name": "Aéroport Intl", "icon": "✈️", "price": 150, "base_rent": 50},
    {
        "index": 12,
        "type": "city",
        "name": "Rome",
        "group": "red",
        "flag": "🇮🇹",
        "price": 220,
        "build_cost": 140,
        "rents": [45, 90, 195, 380, 600],
    },
    {
        "index": 13,
        "type": "city",
        "name": "Berlin",
        "group": "red",
        "flag": "🇩🇪",
        "price": 240,
        "build_cost": 150,
        "rents": [50, 100, 215, 420, 660],
    },
    {"index": 14, "type": "auction", "name": "Enchères", "subtitle": "Échange +$100", "icon": "🔨"},
    {
        "index": 15,
        "type": "city",
        "name": "Moscou",
        "group": "red",
        "flag": "🇷🇺",
        "price": 260,
        "build_cost": 160,
        "rents": [55, 110, 235, 460, 720],
    },
    {
        "index": 16,
        "type": "city",
        "name": "Séoul",
        "group": "yellow",
        "flag": "🇰🇷",
        "price": 280,
        "build_cost": 180,
        "rents": [60, 120, 255, 490, 780],
    },
    {"index": 17, "type": "public", "name": "Port Maritime", "icon": "🚢", "price": 150, "base_rent": 50},
    {
        "index": 18,
        "type": "city",
        "name": "Sydney",
        "group": "yellow",
        "flag": "🇦🇺",
        "price": 300,
        "build_cost": 190,
        "rents": [64, 128, 275, 520, 830],
    },
    {
        "index": 19,
        "type": "city",
        "name": "Dubaï",
        "group": "yellow",
        "flag": "🇦🇪",
        "price": 320,
        "build_cost": 200,
        "rents": [68, 136, 295, 560, 890],
    },
    {
        "index": 20,
        "type": "city",
        "name": "Singapour",
        "group": "green",
        "flag": "🇸🇬",
        "price": 340,
        "build_cost": 210,
        "rents": [72, 144, 315, 590, 930],
    },
    {"index": 21, "type": "chance", "name": "Chance", "subtitle": "Carte aléatoire", "icon": "❓"},
    {
        "index": 22,
        "type": "city",
        "name": "Paris",
        "group": "green",
        "flag": "🇫🇷",
        "price": 360,
        "build_cost": 220,
        "rents": [76, 152, 330, 620, 960],
    },
    {
        "index": 23,
        "type": "city",
        "name": "Londres",
        "group": "green",
        "flag": "🇬🇧",
        "price": 380,
        "build_cost": 230,
        "rents": [80, 160, 350, 650, 1020],
    },
    {"index": 24, "type": "public", "name": "Centrale Énergie", "icon": "⚡", "price": 150, "base_rent": 50},
    {
        "index": 25,
        "type": "city",
        "name": "Zurich",
        "group": "purple",
        "flag": "🇨🇭",
        "price": 400,
        "build_cost": 250,
        "rents": [84, 168, 360, 660, 1040],
    },
    {
        "index": 26,
        "type": "city",
        "name": "Tokyo",
        "group": "purple",
        "flag": "🇯🇵",
        "price": 420,
        "build_cost": 260,
        "rents": [88, 176, 370, 670, 1060],
    },
    {
        "index": 27,
        "type": "city",
        "name": "New York",
        "group": "purple",
        "flag": "🇺🇸",
        "price": 460,
        "build_cost": 280,
        "rents": [95, 190, 395, 710, 1140],
    },
]

GROUP_MEMBERS = {}
PUBLIC_INDICES = []
for _sp in BOARD_SPACES:
    if _sp["type"] == "city":
        GROUP_MEMBERS.setdefault(_sp["group"], []).append(_sp["index"])
    elif _sp["type"] == "public":
        PUBLIC_INDICES.append(_sp["index"])

CHANCE_CARDS = [
    {
        "id": "dividend_200",
        "title": "Dividende Exceptionnel",
        "text": "Vos investissements portent leurs fruits. Recevez $200.",
        "effect": "cash",
        "amount": 200,
        "positive": True,
        "badge": "+$200",
    },
    {
        "id": "lottery_300",
        "title": "Jackpot Urbain",
        "text": "Vous remportez le grand tirage immobilier ! Recevez $300.",
        "effect": "cash",
        "amount": 300,
        "positive": True,
        "badge": "+$300",
    },
    {
        "id": "refund_120",
        "title": "Crédit d'Impôt",
        "text": "L'administration vous rembourse $120.",
        "effect": "cash",
        "amount": 120,
        "positive": True,
        "badge": "+$120",
    },
    {
        "id": "fine_150",
        "title": "Amende Municipale",
        "text": "Travaux non déclarés. Payez $150 à la banque.",
        "effect": "cash",
        "amount": -150,
        "positive": False,
        "badge": "-$150",
    },
    {
        "id": "audit_220",
        "title": "Redressement Fiscal",
        "text": "Contrôle surprise ! Payez $220 immédiatement.",
        "effect": "cash",
        "amount": -220,
        "positive": False,
        "badge": "-$220",
    },
    {
        "id": "renovation_45",
        "title": "Rénovation Obligatoire",
        "text": "Payez $45 par maison construite sur vos terrains.",
        "effect": "per_building",
        "amount": -45,
        "positive": False,
        "badge": "-$45 / maison",
    },
    {
        "id": "tourism_35",
        "title": "Boom Touristique",
        "text": "Recevez $35 pour chacune de vos propriétés !",
        "effect": "per_property",
        "amount": 35,
        "positive": True,
        "badge": "+$35 / bien",
    },
    {
        "id": "collect_all_50",
        "title": "Gala de Charité",
        "text": "Chaque joueur actif vous verse $50 pour votre fondation.",
        "effect": "from_players",
        "amount": 50,
        "positive": True,
        "badge": "+$50 / joueur",
    },
    {
        "id": "pay_all_40",
        "title": "Tournée Générale",
        "text": "Vous régalez la table : versez $40 à chaque joueur actif.",
        "effect": "to_players",
        "amount": 40,
        "positive": False,
        "badge": "-$40 / joueur",
    },
    {
        "id": "goto_start",
        "title": "Vol Direct vers le Départ",
        "text": "Avancez jusqu'à la case Départ et touchez votre salaire !",
        "effect": "move_to",
        "target": START_INDEX,
        "collect_start": True,
        "positive": True,
        "badge": "DÉPART +$",
    },
    {
        "id": "goto_auction",
        "title": "Convocation aux Enchères",
        "text": "Téléportation directe sur la case Enchères !",
        "effect": "move_to",
        "target": AUCTION_INDEX,
        "collect_start": True,
        "positive": True,
        "badge": "ENCHÈRES",
    },
    {
        "id": "goto_ny",
        "title": "Ticket VIP pour New York",
        "text": "Rendez-vous directement sur New York.",
        "effect": "move_to",
        "target": NEW_YORK_INDEX,
        "collect_start": False,
        "positive": True,
        "badge": "NEW YORK",
    },
    {
        "id": "goto_jail",
        "title": "Mandat d'Arrêt",
        "text": "Allez directement en Prison sans toucher le salaire de Départ !",
        "effect": "jail",
        "positive": False,
        "badge": "PRISON",
    },
    {
        "id": "advance_3",
        "title": "Vent Favorable",
        "text": "Avancez de 3 cases sur le plateau.",
        "effect": "move_rel",
        "delta": 3,
        "positive": True,
        "badge": "+3 CASES",
    },
    {
        "id": "retreat_2",
        "title": "Déviation Routière",
        "text": "Reculez de 2 cases en arrière.",
        "effect": "move_rel",
        "delta": -2,
        "positive": False,
        "badge": "-2 CASES",
    },
    {
        "id": "shield_1",
        "title": "Assurance Loyer",
        "text": "Votre prochain loyer dû à un adversaire est annulé !",
        "effect": "rent_shield",
        "positive": True,
        "badge": "BOUCLIER",
    },
]

POWER_CARDS = {
    "loaded_dice": {
        "id": "loaded_dice",
        "name": "Dé Pipé",
        "icon": "🎲",
        "description": "Choisissez exactement le résultat de votre prochain lancer (1 à 6).",
        "needs_target": "number",
    },
    "rent_shield": {
        "id": "rent_shield",
        "name": "Bouclier Loyer",
        "icon": "🛡️",
        "description": "Annule automatiquement le prochain loyer que vous devriez payer.",
        "needs_target": None,
    },
    "sabotage": {
        "id": "sabotage",
        "name": "Sabotage",
        "icon": "💣",
        "description": "Détruit 1 maison sur une ville adverse construite.",
        "needs_target": "enemy_built_city",
    },
    "express_flight": {
        "id": "express_flight",
        "name": "Vol Express",
        "icon": "🛩️",
        "description": "Téléportez-vous immédiatement sur une case libre ou aux Enchères.",
        "needs_target": "flight_space",
    },
    "tax_audit": {
        "id": "tax_audit",
        "name": "Audit Fiscal",
        "icon": "⚖️",
        "description": "Prélève 15% du cash du joueur le plus riche (plafonné à $350).",
        "needs_target": None,
    },
    "rent_boost": {
        "id": "rent_boost",
        "name": "Boom Privé",
        "icon": "📈",
        "description": "Double le loyer d'une de vos villes pendant 2 tours complets.",
        "needs_target": "own_city",
    },
}

MARKET_EVENTS = [
    {
        "id": "tech_boom",
        "title": "Boom des Mégapoles",
        "description": "Séoul, Sydney & Dubaï (+50% loyers) | Asie & Méd. (-30% loyers)",
        "boom_group": "yellow",
        "crash_group": "cyan",
        "public_mult": 1.0,
        "build_discount": 0.0,
    },
    {
        "id": "euro_rally",
        "title": "Essor Européen",
        "description": "Rome, Berlin & Moscou (+50% loyers) | Émergentes (-30% loyers)",
        "boom_group": "red",
        "crash_group": "orange",
        "public_mult": 1.0,
        "build_discount": 0.0,
    },
    {
        "id": "orient_surge",
        "title": "Carrefour d'Orient",
        "description": "Istanbul & Athènes (+50% loyers) | Capitales d'Europe (-30% loyers)",
        "boom_group": "rose",
        "crash_group": "red",
        "public_mult": 1.0,
        "build_discount": 0.0,
    },
    {
        "id": "luxury_surge",
        "title": "Ruée vers le Prestige",
        "description": "Singapour, Paris & Londres (+50% loyers) | Orient (-30% loyers)",
        "boom_group": "green",
        "crash_group": "rose",
        "public_mult": 1.0,
        "build_discount": 0.0,
    },
    {
        "id": "metropolis_peak",
        "title": "Pic des Métropoles",
        "description": "Zurich, Tokyo & New York (+50% loyers) | Mégapoles (-30% loyers)",
        "boom_group": "purple",
        "crash_group": "yellow",
        "public_mult": 1.0,
        "build_discount": 0.0,
    },
    {
        "id": "emerging_boom",
        "title": "Éveil des Émergentes",
        "description": "Bangkok, Caire & Madrid (+50% loyers) | Prestige (-30% loyers)",
        "boom_group": "cyan",
        "crash_group": "green",
        "public_mult": 1.0,
        "build_discount": 0.0,
    },
    {
        "id": "transit_golden_age",
        "title": "Âge d'Or des Transports",
        "description": "Propriétés Publiques +60% loyers | Construction -25% ce tour !",
        "boom_group": None,
        "crash_group": None,
        "public_mult": 1.6,
        "build_discount": 0.25,
    },
    {
        "id": "building_subsidy",
        "title": "Plan de Relance Immobilier",
        "description": "Coût des maisons -35% pour tous les joueurs ce tour !",
        "boom_group": None,
        "crash_group": None,
        "public_mult": 1.0,
        "build_discount": 0.35,
    },
]

DEFAULT_RULES = {
    "mode": "classic",
    "max_players": 6,
    "min_players_to_start": 3,
    "win_goal": 5000,
    "max_rounds": 50,
    "dice_mode": "one_die",
    "triple_six_jail": True,
    "starting_cash": 1000,
    "turn_order_bonus": True,
    "salary": 200,
    "exact_start_double": False,
    "debt_limit": -500,
    "jail_rent_collection": True,
    "tax_jackpot": False,
    "auction_on_decline": False,
    "free_trading": True,
    "build_without_monopoly": False,
    "turn_timer_seconds": 0,
    "dynamic_market": False,
    "hostile_takeover": False,
    "chaos_powers": False,
    "all_in_auction": False,
    "turbo_inflation": False,
    "starter_properties": 0,
}

GAME_MODES = {
    "classic": {
        "id": "classic",
        "name": "Classique Plato",
        "icon": "🎩",
        "tagline": "Les règles authentiques de Bankroll sur Plato.",
        "description": (
            "1 dé (6 = rejouer), salaire $200, dette tolérée jusqu'à -$500, "
            "revente à 80%, prison 3 tours (caution $150), enchères d'échange (+$100)."
        ),
        "preset": {
            "win_goal": 5000,
            "max_rounds": 50,
            "dice_mode": "one_die",
            "starting_cash": 1000,
            "turn_order_bonus": True,
            "salary": 200,
            "debt_limit": -500,
            "jail_rent_collection": True,
            "tax_jackpot": False,
            "auction_on_decline": False,
            "dynamic_market": False,
            "hostile_takeover": False,
            "chaos_powers": False,
            "all_in_auction": False,
            "turbo_inflation": False,
            "starter_properties": 0,
        },
    },
    "dynamic_market": {
        "id": "dynamic_market",
        "name": "Bourse Dynamique",
        "icon": "📈",
        "tagline": "La valeur des loyers fluctue à chaque tour de table.",
        "description": (
            "Chaque tour déclenche un événement boursier : secteur en Boom (+50%), "
            "secteur en Krach (-30%), boom des transports ou subvention construction."
        ),
        "preset": {
            "win_goal": 5000,
            "max_rounds": 45,
            "dice_mode": "one_die",
            "starting_cash": 1100,
            "turn_order_bonus": True,
            "salary": 200,
            "debt_limit": -500,
            "dynamic_market": True,
            "hostile_takeover": False,
            "chaos_powers": False,
            "all_in_auction": False,
            "turbo_inflation": False,
            "starter_properties": 0,
        },
    },
    "hostile_takeover": {
        "id": "hostile_takeover",
        "name": "OPA Hostile",
        "icon": "🦈",
        "tagline": "Rachetez de force les villes de vos rivaux !",
        "description": (
            "En atterrissant sur une ville adverse (après avoir payé le loyer), vous pouvez "
            "l'arracher de force pour 150% de sa valeur (200% si construite), sauf Bouclier."
        ),
        "preset": {
            "win_goal": 7000,
            "max_rounds": 50,
            "dice_mode": "one_die",
            "starting_cash": 1200,
            "turn_order_bonus": True,
            "salary": 250,
            "debt_limit": -500,
            "dynamic_market": False,
            "hostile_takeover": True,
            "chaos_powers": False,
            "all_in_auction": False,
            "turbo_inflation": False,
            "starter_properties": 0,
        },
    },
    "chaos_powers": {
        "id": "chaos_powers",
        "name": "Chaos & Pouvoirs",
        "icon": "⚡",
        "tagline": "Cartes Pouvoir tactiques : Dé Pipé, Sabotage, Audit...",
        "description": (
            "Chaque joueur démarre avec 2 Cartes Pouvoir et en pioche une à chaque passage "
            "au Départ (max 3 en main). Jouez-les avant de lancer le dé !"
        ),
        "preset": {
            "win_goal": 5000,
            "max_rounds": 40,
            "dice_mode": "one_die",
            "starting_cash": 1000,
            "turn_order_bonus": True,
            "salary": 200,
            "debt_limit": -500,
            "dynamic_market": False,
            "hostile_takeover": False,
            "chaos_powers": True,
            "all_in_auction": False,
            "turbo_inflation": False,
            "starter_properties": 0,
        },
    },
    "all_in_auction": {
        "id": "all_in_auction",
        "name": "Enchères Totales",
        "icon": "🔨",
        "tagline": "Zéro prix fixe : chaque terrain libre part aux enchères !",
        "description": (
            "Impossible d'acheter directement : chaque terrain libre déclenche une enchère "
            "cash rapide (mise de départ à 50% du prix) entre tous les joueurs."
        ),
        "preset": {
            "win_goal": 5000,
            "max_rounds": 40,
            "dice_mode": "one_die",
            "starting_cash": 1200,
            "turn_order_bonus": True,
            "salary": 200,
            "debt_limit": -500,
            "auction_on_decline": True,
            "dynamic_market": False,
            "hostile_takeover": False,
            "chaos_powers": False,
            "all_in_auction": True,
            "turbo_inflation": False,
            "starter_properties": 0,
        },
    },
    "turbo_blitz": {
        "id": "turbo_blitz",
        "name": "Turbo Blitz",
        "icon": "🚀",
        "tagline": "Parties express : biens de départ & inflation des loyers.",
        "description": (
            "Capital $1,800 + 2 propriétés aléatoires au départ, salaire $400, objectif $7,000 "
            "en 25 tours max, et +25% d'inflation sur tous les loyers tous les 3 tours !"
        ),
        "preset": {
            "win_goal": 7000,
            "max_rounds": 25,
            "dice_mode": "one_die",
            "starting_cash": 1800,
            "turn_order_bonus": True,
            "salary": 400,
            "debt_limit": -500,
            "dynamic_market": False,
            "hostile_takeover": False,
            "chaos_powers": False,
            "all_in_auction": False,
            "turbo_inflation": True,
            "starter_properties": 2,
        },
    },
}


def sanitize_rules(raw_rules: dict | None, apply_mode_preset: bool = False) -> dict:
    """Valide et borne les règles configurées par l'hôte."""
    rules = copy.deepcopy(DEFAULT_RULES)
    if not isinstance(raw_rules, dict):
        return rules

    mode = str(raw_rules.get("mode", rules["mode"]))
    if mode not in GAME_MODES:
        mode = "classic"
    rules["mode"] = mode

    if apply_mode_preset:
        rules.update(GAME_MODES[mode]["preset"])

    def _int_choice(key: str, allowed: list[int], default: int) -> int:
        val = raw_rules.get(key, default)
        try:
            ival = int(val)
        except (TypeError, ValueError):
            return default
        if ival in allowed:
            return ival
        return min(allowed, key=lambda x: abs(x - ival))

    def _bool_val(key: str, default: bool) -> bool:
        if key not in raw_rules:
            return default
        val = raw_rules[key]
        if isinstance(val, bool):
            return val
        if isinstance(val, str):
            return val.lower() in ("1", "true", "yes", "on")
        return bool(val)

    if not apply_mode_preset:
        rules["win_goal"] = _int_choice("win_goal", [0, 3000, 5000, 7000, 10000], rules["win_goal"])
        rules["max_rounds"] = _int_choice("max_rounds", [0, 20, 25, 30, 40, 45, 50], rules["max_rounds"])
        rules["starting_cash"] = _int_choice(
            "starting_cash", [800, 1000, 1100, 1200, 1500, 1800, 2000], rules["starting_cash"]
        )
        rules["salary"] = _int_choice("salary", [150, 200, 250, 300, 400], rules["salary"])
        rules["debt_limit"] = _int_choice("debt_limit", [0, -300, -500, -1000], rules["debt_limit"])
        rules["starter_properties"] = _int_choice("starter_properties", [0, 1, 2], rules["starter_properties"])

        dice_mode = raw_rules.get("dice_mode", rules["dice_mode"])
        rules["dice_mode"] = dice_mode if dice_mode in ("one_die", "two_dice") else "one_die"

        for bkey in (
            "triple_six_jail",
            "turn_order_bonus",
            "exact_start_double",
            "jail_rent_collection",
            "tax_jackpot",
            "auction_on_decline",
            "free_trading",
            "build_without_monopoly",
            "dynamic_market",
            "hostile_takeover",
            "chaos_powers",
            "all_in_auction",
            "turbo_inflation",
        ):
            rules[bkey] = _bool_val(bkey, rules[bkey])

    rules["max_players"] = _int_choice("max_players", [3, 4, 5, 6], int(raw_rules.get("max_players", 6)))
    rules["min_players_to_start"] = _int_choice(
        "min_players_to_start", [2, 3], int(raw_rules.get("min_players_to_start", 3))
    )
    rules["turn_timer_seconds"] = _int_choice(
        "turn_timer_seconds", [0, 30, 45, 60], int(raw_rules.get("turn_timer_seconds", 0))
    )
    return rules


def get_public_config() -> dict:
    """Retourne les données statiques nécessaires au frontend."""
    return {
        "board": BOARD_SPACES,
        "board_size": BOARD_SIZE,
        "corners": {
            "start": START_INDEX,
            "jail": JAIL_INDEX,
            "auction": AUCTION_INDEX,
            "chance": CHANCE_INDEX,
        },
        "color_groups": COLOR_GROUPS,
        "group_members": GROUP_MEMBERS,
        "public_indices": PUBLIC_INDICES,
        "power_cards": POWER_CARDS,
        "game_modes": GAME_MODES,
        "default_rules": DEFAULT_RULES,
        "avatars": AVATARS,
        "player_colors": PLAYER_COLORS,
    }
