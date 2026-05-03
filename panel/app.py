"""
Imperiale RP — Panel Web
Flask backend | Connexion via Discord ID | Admin panel
Lance avec : python3 panel/app.py
Accès : http://localhost:5000
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import sqlite3
import json
from functools import wraps

from config import DATABASE_PATH, METIERS, ITEMS_CATALOG  # type: ignore
try:
    from cogs.garage import VEHICULES_CATALOGUE  # type: ignore
except Exception:
    VEHICULES_CATALOGUE = {}

app = Flask(__name__)
app.secret_key = "imperiale_rp_secret_key_2025"

ADMIN_PASSWORD = "admin1234"  # Change this!


# ─────────────────────────────────────────────────────────────────────────────
#  Helpers DB (sync pour Flask)
# ─────────────────────────────────────────────────────────────────────────────
def get_db():
    db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), DATABASE_PATH)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def query(sql, params=(), one=False):
    conn = get_db()
    try:
        cur = conn.execute(sql, params)
        rv = cur.fetchone() if one else cur.fetchall()
        return rv
    finally:
        conn.close()


def execute(sql, params=()):
    conn = get_db()
    try:
        conn.execute(sql, params)
        conn.commit()
    finally:
        conn.close()


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "joueur_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("is_admin"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


# ─────────────────────────────────────────────────────────────────────────────
#  ROUTES PRINCIPALES
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    if "joueur_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        discord_id = request.form.get("discord_id", "").strip()
        password = request.form.get("password", "").strip()

        # Admin login
        if discord_id == "admin" and password == ADMIN_PASSWORD:
            session["is_admin"] = True
            session["joueur_id"] = "admin"
            session["joueur_nom"] = "Administrateur"
            return redirect(url_for("admin"))

        # Joueur login
        joueur = query("SELECT * FROM joueurs WHERE discord_id = ?", (discord_id,), one=True)
        if joueur:
            session["joueur_id"] = discord_id
            session["joueur_nom"] = joueur["nom"]
            session["is_admin"] = False
            return redirect(url_for("dashboard"))
        else:
            error = "ID Discord introuvable. Utilise /telephone sur le serveur Discord d'abord."

    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    jid = session["joueur_id"]
    joueur = query("SELECT * FROM joueurs WHERE discord_id = ?", (jid,), one=True)
    if not joueur:
        return redirect(url_for("logout"))

    # Inventaire
    items = query("SELECT * FROM inventaire WHERE joueur_id = ? AND quantite > 0", (jid,))
    items_enriched = []
    for it in items:
        info = ITEMS_CATALOG.get(it["item_id"], {"emoji": "📦", "nom": it["item_id"], "cat": "?", "poids": 0})
        items_enriched.append({**dict(it), **info})

    # Véhicules
    vehicules = query("SELECT * FROM vehicules WHERE owner_id = ?", (jid,))
    vehicules_enriched = []
    for v in vehicules:
        info = VEHICULES_CATALOGUE.get(v["modele"], {"nom": v["modele"], "emoji": "🚗", "cat": "?"})
        vehicules_enriched.append({**dict(v), **info})

    # Maison
    maison = query("SELECT * FROM maisons WHERE owner_id = ?", (jid,), one=True)

    # Gang
    gang_info = query("""
        SELECT g.*, gm.grade FROM gangs g
        JOIN gang_membres gm ON g.id = gm.gang_id
        WHERE gm.joueur_id = ?
    """, (jid,), one=True)

    # Transactions récentes
    transactions = query(
        "SELECT * FROM transactions WHERE joueur_id = ? ORDER BY created_at DESC LIMIT 8",
        (jid,)
    )

    # SMS non lus
    sms_count = query("SELECT COUNT(*) as c FROM sms WHERE a = ? AND lu = 0", (jid,), one=True)
    nb_sms = sms_count["c"] if sms_count else 0

    # Missions du jour
    missions = query(
        "SELECT * FROM missions WHERE joueur_id = ? AND date_jour = date('now')",
        (jid,)
    )

    metier_info = METIERS.get(dict(joueur)["metier"], METIERS["citoyen"])

    return render_template("dashboard.html",
        joueur=dict(joueur),
        metier_info=metier_info,
        items=items_enriched,
        vehicules=vehicules_enriched,
        maison=dict(maison) if maison else None,
        gang=dict(gang_info) if gang_info else None,
        transactions=[dict(t) for t in transactions],
        nb_sms=nb_sms,
        missions=[dict(m) for m in missions],
    )


@app.route("/telephone")
@login_required
def telephone():
    jid = session["joueur_id"]
    joueur = query("SELECT * FROM joueurs WHERE discord_id = ?", (jid,), one=True)
    sms_recus = query("SELECT * FROM sms WHERE a = ? ORDER BY created_at DESC LIMIT 20", (jid,))
    sms_envoyes = query("SELECT * FROM sms WHERE de = ? ORDER BY created_at DESC LIMIT 20", (jid,))
    transactions = query("SELECT * FROM transactions WHERE joueur_id = ? ORDER BY created_at DESC LIMIT 10", (jid,))
    ig_posts = query("SELECT * FROM instagram_posts ORDER BY created_at DESC LIMIT 10")
    darkchat = query("SELECT * FROM darkchat ORDER BY created_at DESC LIMIT 15")
    return render_template("telephone.html",
        joueur=dict(joueur),
        sms_recus=[dict(s) for s in sms_recus],
        sms_envoyes=[dict(s) for s in sms_envoyes],
        transactions=[dict(t) for t in transactions],
        ig_posts=[dict(p) for p in ig_posts],
        darkchat=[dict(m) for m in darkchat],
    )


@app.route("/classement")
def classement():
    joueurs = query("""
        SELECT *, (argent_cash + argent_banque) as total
        FROM joueurs ORDER BY total DESC LIMIT 20
    """)
    gangs = query("""
        SELECT g.*, COUNT(gm.joueur_id) as nb_membres
        FROM gangs g LEFT JOIN gang_membres gm ON g.id = gm.gang_id
        GROUP BY g.id ORDER BY g.solde DESC LIMIT 10
    """)
    return render_template("classement.html",
        joueurs=[dict(j) for j in joueurs],
        gangs=[dict(g) for g in gangs],
        metiers=METIERS
    )


# ─────────────────────────────────────────────────────────────────────────────
#  ADMIN
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/admin")
@admin_required
def admin():
    joueurs = query("SELECT * FROM joueurs ORDER BY created_at DESC")
    gangs = query("SELECT * FROM gangs")
    stats = {
        "nb_joueurs": query("SELECT COUNT(*) as c FROM joueurs", one=True)["c"],
        "nb_gangs": query("SELECT COUNT(*) as c FROM gangs", one=True)["c"],
        "nb_vehicules": query("SELECT COUNT(*) as c FROM vehicules", one=True)["c"],
        "nb_maisons": query("SELECT COUNT(*) as c FROM maisons", one=True)["c"],
        "argent_total": query("SELECT SUM(argent_cash + argent_banque) as s FROM joueurs", one=True)["s"] or 0,
    }
    return render_template("admin.html",
        joueurs=[dict(j) for j in joueurs],
        gangs=[dict(g) for g in gangs],
        stats=stats,
        metiers=METIERS,
        items_catalog=ITEMS_CATALOG
    )


# ─────────────────────────────────────────────────────────────────────────────
#  API JSON
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/api/joueur/<discord_id>")
def api_joueur(discord_id):
    j = query("SELECT * FROM joueurs WHERE discord_id = ?", (discord_id,), one=True)
    if not j:
        return jsonify({"error": "Joueur introuvable"}), 404
    return jsonify(dict(j))


@app.route("/api/admin/argent", methods=["POST"])
@admin_required
def api_admin_argent():
    data = request.json
    discord_id = data.get("discord_id")
    montant = int(data.get("montant", 0))
    type_ = data.get("type", "cash")  # cash ou banque
    j = query("SELECT * FROM joueurs WHERE discord_id = ?", (discord_id,), one=True)
    if not j:
        return jsonify({"error": "Joueur introuvable"}), 404
    if type_ == "banque":
        execute("UPDATE joueurs SET argent_banque = argent_banque + ? WHERE discord_id = ?", (montant, discord_id))
    else:
        execute("UPDATE joueurs SET argent_cash = argent_cash + ? WHERE discord_id = ?", (montant, discord_id))
    execute("INSERT INTO transactions (joueur_id, type, montant, description) VALUES (?,?,?,?)",
            (discord_id, "admin_credit", montant, f"Admin : +${montant} ({type_})"))
    return jsonify({"success": True, "message": f"+${montant:,} ({type_}) ajouté à {j['nom']}"})


@app.route("/api/admin/metier", methods=["POST"])
@admin_required
def api_admin_metier():
    data = request.json
    discord_id = data.get("discord_id")
    metier = data.get("metier")
    if metier not in METIERS:
        return jsonify({"error": "Métier invalide"}), 400
    execute("UPDATE joueurs SET metier = ?, grade = 0 WHERE discord_id = ?", (metier, discord_id))
    return jsonify({"success": True})


@app.route("/api/admin/prison", methods=["POST"])
@admin_required
def api_admin_prison():
    data = request.json
    discord_id = data.get("discord_id")
    action = data.get("action")  # emprisonner / liberer
    minutes = int(data.get("minutes", 10))
    if action == "emprisonner":
        execute("UPDATE joueurs SET en_prison = 1, minutes_prison = ? WHERE discord_id = ?", (minutes, discord_id))
    else:
        execute("UPDATE joueurs SET en_prison = 0, minutes_prison = 0 WHERE discord_id = ?", (discord_id,))
    return jsonify({"success": True})


@app.route("/api/admin/item", methods=["POST"])
@admin_required
def api_admin_item():
    data = request.json
    discord_id = data.get("discord_id")
    item_id = data.get("item_id")
    quantite = int(data.get("quantite", 1))
    if item_id not in ITEMS_CATALOG:
        return jsonify({"error": "Item inconnu"}), 400
    execute("""
        INSERT INTO inventaire (joueur_id, item_id, quantite)
        VALUES (?, ?, ?)
        ON CONFLICT(joueur_id, item_id)
        DO UPDATE SET quantite = quantite + excluded.quantite
    """, (discord_id, item_id, quantite))
    return jsonify({"success": True})


@app.route("/api/admin/reset_sante", methods=["POST"])
@admin_required
def api_admin_reset_sante():
    data = request.json
    discord_id = data.get("discord_id")
    execute("UPDATE joueurs SET sante=100, faim=100, soif=100 WHERE discord_id = ?", (discord_id,))
    return jsonify({"success": True})


@app.route("/api/sms/envoyer", methods=["POST"])
@login_required
def api_sms_envoyer():
    data = request.json
    dest = data.get("destinataire")
    msg = data.get("message", "")[:200]
    dest_j = query("SELECT * FROM joueurs WHERE discord_id = ?", (dest,), one=True)
    if not dest_j:
        return jsonify({"error": "Destinataire introuvable"}), 404
    execute("INSERT INTO sms (de, a, message) VALUES (?,?,?)", (session["joueur_id"], dest, msg))
    return jsonify({"success": True})


@app.route("/api/instagram/poster", methods=["POST"])
@login_required
def api_ig_poster():
    data = request.json
    contenu = data.get("contenu", "")[:280]
    execute("INSERT INTO instagram_posts (auteur_id, contenu) VALUES (?,?)", (session["joueur_id"], contenu))
    return jsonify({"success": True})


@app.route("/api/stats/global")
def api_stats():
    joueurs = query("SELECT COUNT(*) as c FROM joueurs", one=True)["c"]
    gangs = query("SELECT COUNT(*) as c FROM gangs", one=True)["c"]
    transactions = query("SELECT COUNT(*) as c FROM transactions", one=True)["c"]
    argent = query("SELECT SUM(argent_cash+argent_banque) as s FROM joueurs", one=True)["s"] or 0
    return jsonify({
        "joueurs": joueurs,
        "gangs": gangs,
        "transactions": transactions,
        "argent_en_circulation": argent,
    })


def init_db_panel():
    """Initialise la base de données si elle n'existe pas encore."""
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS joueurs (
            discord_id TEXT PRIMARY KEY, nom TEXT NOT NULL,
            metier TEXT DEFAULT 'citoyen', argent_cash INTEGER DEFAULT 500,
            argent_banque INTEGER DEFAULT 1000, crypto_btc REAL DEFAULT 0.0,
            sante INTEGER DEFAULT 100, faim INTEGER DEFAULT 100, soif INTEGER DEFAULT 100,
            en_prison INTEGER DEFAULT 0, minutes_prison INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS inventaire (
            id INTEGER PRIMARY KEY AUTOINCREMENT, joueur_id TEXT,
            item_id TEXT, quantite INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS sms (
            id INTEGER PRIMARY KEY AUTOINCREMENT, de TEXT, a TEXT,
            message TEXT, lu INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS instagram_posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT, auteur_id TEXT,
            contenu TEXT, likes INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS darkchat (
            id INTEGER PRIMARY KEY AUTOINCREMENT, pseudo_anon TEXT,
            message TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT, joueur_id TEXT,
            type TEXT, montant INTEGER, description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS vehicules (
            id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id TEXT,
            modele TEXT, plaque TEXT UNIQUE, couleur TEXT DEFAULT 'Noir',
            carburant INTEGER DEFAULT 100, assure INTEGER DEFAULT 0,
            coffre TEXT DEFAULT '{}'
        );
        CREATE TABLE IF NOT EXISTS maisons (
            id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id TEXT UNIQUE,
            adresse TEXT, niveau INTEGER DEFAULT 1,
            valeur INTEGER DEFAULT 50000, loyer INTEGER DEFAULT 500,
            coffre TEXT DEFAULT '{}'
        );
        CREATE TABLE IF NOT EXISTS gangs (
            id INTEGER PRIMARY KEY AUTOINCREMENT, nom TEXT UNIQUE,
            tag TEXT UNIQUE, couleur TEXT DEFAULT '#ff0000',
            description TEXT DEFAULT '', solde INTEGER DEFAULT 0,
            territoire TEXT DEFAULT 'Aucun'
        );
        CREATE TABLE IF NOT EXISTS gang_membres (
            gang_id INTEGER, joueur_id TEXT PRIMARY KEY,
            grade TEXT DEFAULT 'Recrue'
        );
        CREATE TABLE IF NOT EXISTS missions (
            id INTEGER PRIMARY KEY AUTOINCREMENT, joueur_id TEXT,
            description TEXT, objectif INTEGER DEFAULT 1,
            progres INTEGER DEFAULT 0, recompense INTEGER DEFAULT 500,
            complete INTEGER DEFAULT 0, date_jour TEXT DEFAULT (date('now'))
        );
    """)
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db_panel()
    port = int(os.environ.get("PORT", 5000))
    host = "0.0.0.0" if os.environ.get("RAILWAY_ENVIRONMENT") else "127.0.0.1"
    debug = not bool(os.environ.get("RAILWAY_ENVIRONMENT"))
    print("\n" + "="*50)
    print("  🏙️  IMPERIALE RP — Panel Web")
    print(f"  📡  http://localhost:{port}")
    print("  🔑  Admin : ID=admin | MDP=admin1234")
    print("="*50 + "\n")
    app.run(debug=debug, host=host, port=port)
