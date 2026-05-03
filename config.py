import os
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

TOKEN = os.getenv("DISCORD_TOKEN", "TON_TOKEN_ICI")
DATABASE_PATH = "data/imperiale.db"

# ── Couleurs embed ──────────────────────────────────────────────────────────
COLOR_MAIN    = 0x2B2D31   # gris Discord dark
COLOR_POLICE  = 0x1A6FBF   # bleu police
COLOR_SAMU    = 0xE63946    # rouge ambulance
COLOR_CRIME   = 0x8B0000   # rouge sombre criminel
COLOR_PHONE   = 0x0D1117   # noir téléphone
COLOR_SUCCESS = 0x57F287
COLOR_ERROR   = 0xED4245
COLOR_GOLD    = 0xFFD700

# ── Métiers disponibles ──────────────────────────────────────────────────────
METIERS = {
    "citoyen":    {"label": "👤 Citoyen",         "color": COLOR_MAIN,   "salaire": 500},
    "police":     {"label": "🚓 Police",           "color": COLOR_POLICE, "salaire": 3500},
    "ambulance":  {"label": "🚑 Ambulance / SAMU", "color": COLOR_SAMU,   "salaire": 3000},
    "mecanicien": {"label": "🔧 Mécanicien",       "color": 0xF4A261,     "salaire": 2500},
    "taxi":       {"label": "🚕 Taxi",             "color": COLOR_GOLD,   "salaire": 2000},
    "banquier":   {"label": "🏦 Banquier",         "color": 0x2ECC71,     "salaire": 4000},
    "dealer":     {"label": "💊 Dealer",           "color": COLOR_CRIME,  "salaire": 0},
}

# ── Grades police ────────────────────────────────────────────────────────────
GRADES_POLICE = ["Stagiaire", "Agent", "Brigadier", "Capitaine", "Commandant", "Commissaire"]

# ── Items inventaire (emoji, poids) ─────────────────────────────────────────
ITEMS_CATALOG = {
    # Nourriture
    "burger":       {"emoji": "🍔", "nom": "Burger",          "cat": "nourriture", "poids": 0.3, "faim": 40},
    "eau":          {"emoji": "💧", "nom": "Eau",             "cat": "nourriture", "poids": 0.5, "soif": 50},
    "pizza":        {"emoji": "🍕", "nom": "Pizza",           "cat": "nourriture", "poids": 0.4, "faim": 60},
    "cafe":         {"emoji": "☕", "nom": "Café",            "cat": "nourriture", "poids": 0.2, "soif": 20, "energie": 15},
    # Médical
    "bandage":      {"emoji": "🩹", "nom": "Bandage",         "cat": "medical",    "poids": 0.1, "sante": 20},
    "kit_medical":  {"emoji": "🏥", "nom": "Kit Médical",     "cat": "medical",    "poids": 0.5, "sante": 60},
    "morphine":     {"emoji": "💉", "nom": "Morphine",        "cat": "medical",    "poids": 0.2, "sante": 40},
    # Armes
    "couteau":      {"emoji": "🔪", "nom": "Couteau",         "cat": "arme",       "poids": 0.3},
    "pistolet":     {"emoji": "🔫", "nom": "Pistolet",        "cat": "arme",       "poids": 1.2},
    # Drogues
    "weed":         {"emoji": "🌿", "nom": "Weed",            "cat": "drogue",     "poids": 0.1},
    "cocaine":      {"emoji": "❄️",  "nom": "Cocaïne",        "cat": "drogue",     "poids": 0.1},
    "meth":         {"emoji": "💎", "nom": "Meth",            "cat": "drogue",     "poids": 0.1},
    "heroine":      {"emoji": "🩸", "nom": "Héroïne",         "cat": "drogue",     "poids": 0.1},
    # Outils
    "cle_voiture":  {"emoji": "🔑", "nom": "Clé Voiture",     "cat": "outil",      "poids": 0.1},
    "perceuse":     {"emoji": "🪛",  "nom": "Perceuse",        "cat": "outil",      "poids": 2.0},
    "masque":       {"emoji": "🎭", "nom": "Masque",          "cat": "outil",      "poids": 0.2},
    "sac_argent":   {"emoji": "💰", "nom": "Sac d'argent",    "cat": "outil",      "poids": 5.0},
    # Crypto / Finance
    "bitcoin":      {"emoji": "₿",  "nom": "Bitcoin",         "cat": "finance",    "poids": 0.0},
    "billet_100":   {"emoji": "💵", "nom": "Billet 100$",     "cat": "finance",    "poids": 0.01},
}

POIDS_MAX = 30.0  # kg max inventaire

# ── Drogues recettes ─────────────────────────────────────────────────────────
DROGUES_RECETTES = {
    "weed":    {"ingredients": {"graine_weed": 3},    "temps": 60,  "prix_vente": 150, "risque": "faible"},
    "cocaine": {"ingredients": {"poudre_blanche": 5}, "temps": 90,  "prix_vente": 350, "risque": "moyen"},
    "meth":    {"ingredients": {"produit_chimique": 4, "tube": 2}, "temps": 120, "prix_vente": 500, "risque": "élevé"},
    "heroine": {"ingredients": {"opium": 6},           "temps": 180, "prix_vente": 700, "risque": "très élevé"},
}

# ── Braquages ────────────────────────────────────────────────────────────────
BRAQUAGES = {
    "epicerie": {
        "nom": "🏪 Épicerie",
        "difficulte": "⭐",
        "joueurs": 1,
        "gain_min": 500, "gain_max": 1500,
        "temps": 30,
        "risque": 20,
        "description": "Braque la caisse d'une épicerie du coin."
    },
    "station": {
        "nom": "⛽ Station-service",
        "difficulte": "⭐⭐",
        "joueurs": 1,
        "gain_min": 1000, "gain_max": 3000,
        "temps": 45,
        "risque": 35,
        "description": "Vide la caisse de la station-service."
    },
    "bijouterie": {
        "nom": "💎 Bijouterie",
        "difficulte": "⭐⭐⭐",
        "joueurs": 2,
        "gain_min": 5000, "gain_max": 12000,
        "temps": 90,
        "risque": 55,
        "description": "Attaque en équipe, brise les vitrines, prend les bijoux."
    },
    "banque": {
        "nom": "🏦 Banque Centrale",
        "difficulte": "⭐⭐⭐⭐",
        "joueurs": 3,
        "gain_min": 20000, "gain_max": 50000,
        "temps": 180,
        "risque": 75,
        "description": "Le gros coup. Il faut une équipe, du matos et de la discrétion."
    },
    "fourgon": {
        "nom": "🚐 Fourgon blindé",
        "difficulte": "⭐⭐⭐⭐⭐",
        "joueurs": 4,
        "gain_min": 40000, "gain_max": 100000,
        "temps": 240,
        "risque": 90,
        "description": "Intercepter et vider un fourgon de la Banque Centrale. Risque maximal."
    },
}
