"""
Imperiale RP — Database Manager
SQLite via aiosqlite
"""
import aiosqlite
import json
from config import DATABASE_PATH, ITEMS_CATALOG


async def init_db():
    async with aiosqlite.connect(DATABASE_PATH) as db:
        # ── Joueurs ──────────────────────────────────────────────────────────
        await db.execute("""
            CREATE TABLE IF NOT EXISTS joueurs (
                discord_id   TEXT PRIMARY KEY,
                nom          TEXT NOT NULL,
                metier       TEXT DEFAULT 'citoyen',
                grade        INTEGER DEFAULT 0,
                argent_cash  INTEGER DEFAULT 500,
                argent_banque INTEGER DEFAULT 0,
                crypto_btc   REAL DEFAULT 0.0,
                faim         INTEGER DEFAULT 100,
                soif         INTEGER DEFAULT 100,
                sante        INTEGER DEFAULT 100,
                en_prison    INTEGER DEFAULT 0,
                minutes_prison INTEGER DEFAULT 0,
                pin_telephone TEXT DEFAULT NULL,
                telephone_verrouille INTEGER DEFAULT 0,
                created_at   TEXT DEFAULT (datetime('now'))
            )
        """)
        # ── Inventaire ───────────────────────────────────────────────────────
        await db.execute("""
            CREATE TABLE IF NOT EXISTS inventaire (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                joueur_id TEXT NOT NULL,
                item_id   TEXT NOT NULL,
                quantite  INTEGER DEFAULT 1,
                FOREIGN KEY(joueur_id) REFERENCES joueurs(discord_id),
                UNIQUE(joueur_id, item_id)
            )
        """)
        # ── SMS ──────────────────────────────────────────────────────────────
        await db.execute("""
            CREATE TABLE IF NOT EXISTS sms (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                de         TEXT NOT NULL,
                a          TEXT NOT NULL,
                message    TEXT NOT NULL,
                lu         INTEGER DEFAULT 0,
                created_at TEXT DEFAULT (datetime('now'))
            )
        """)
        # ── Contacts téléphone ───────────────────────────────────────────────
        await db.execute("""
            CREATE TABLE IF NOT EXISTS contacts (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                joueur_id TEXT NOT NULL,
                contact_id TEXT NOT NULL,
                surnom    TEXT,
                UNIQUE(joueur_id, contact_id)
            )
        """)
        # ── Posts Instagram RP ───────────────────────────────────────────────
        await db.execute("""
            CREATE TABLE IF NOT EXISTS instagram_posts (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                auteur_id  TEXT NOT NULL,
                contenu    TEXT NOT NULL,
                likes      INTEGER DEFAULT 0,
                created_at TEXT DEFAULT (datetime('now'))
            )
        """)
        # ── Posts DarkChat ───────────────────────────────────────────────────
        await db.execute("""
            CREATE TABLE IF NOT EXISTS darkchat (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                auteur_id  TEXT NOT NULL,
                pseudo_anon TEXT NOT NULL,
                message    TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now'))
            )
        """)
        # ── Transactions bancaires ───────────────────────────────────────────
        await db.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                joueur_id   TEXT NOT NULL,
                type        TEXT NOT NULL,
                montant     INTEGER NOT NULL,
                description TEXT,
                created_at  TEXT DEFAULT (datetime('now'))
            )
        """)
        # ── Dossiers police (MDT) ────────────────────────────────────────────
        await db.execute("""
            CREATE TABLE IF NOT EXISTS dossiers_police (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                suspect_id   TEXT NOT NULL,
                officier_id  TEXT NOT NULL,
                motif        TEXT NOT NULL,
                details      TEXT,
                statut       TEXT DEFAULT 'ouvert',
                created_at   TEXT DEFAULT (datetime('now'))
            )
        """)
        # ── Mandats ──────────────────────────────────────────────────────────
        await db.execute("""
            CREATE TABLE IF NOT EXISTS mandats (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                suspect_id  TEXT NOT NULL,
                officier_id TEXT NOT NULL,
                raison      TEXT NOT NULL,
                actif       INTEGER DEFAULT 1,
                created_at  TEXT DEFAULT (datetime('now'))
            )
        """)
        # ── Braquages en cours ───────────────────────────────────────────────
        await db.execute("""
            CREATE TABLE IF NOT EXISTS braquages_actifs (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                type_braquage TEXT NOT NULL,
                chef_id      TEXT NOT NULL,
                membres      TEXT DEFAULT '[]',
                statut       TEXT DEFAULT 'preparation',
                etape        INTEGER DEFAULT 0,
                created_at   TEXT DEFAULT (datetime('now'))
            )
        """)
        # ── Véhicules ────────────────────────────────────────────────────────
        await db.execute("""
            CREATE TABLE IF NOT EXISTS vehicules (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id    TEXT NOT NULL,
                modele      TEXT NOT NULL,
                plaque      TEXT UNIQUE NOT NULL,
                couleur     TEXT DEFAULT 'Noire',
                valeur      INTEGER DEFAULT 0,
                assure      INTEGER DEFAULT 0,
                carburant   INTEGER DEFAULT 100,
                coffre      TEXT DEFAULT '{}',
                created_at  TEXT DEFAULT (datetime('now'))
            )
        """)
        # ── Maisons ──────────────────────────────────────────────────────────
        await db.execute("""
            CREATE TABLE IF NOT EXISTS maisons (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id    TEXT UNIQUE,
                adresse     TEXT NOT NULL,
                niveau      INTEGER DEFAULT 1,
                valeur      INTEGER DEFAULT 0,
                loyer       INTEGER DEFAULT 0,
                coffre      TEXT DEFAULT '{}',
                created_at  TEXT DEFAULT (datetime('now'))
            )
        """)
        # ── Gangs ────────────────────────────────────────────────────────────
        await db.execute("""
            CREATE TABLE IF NOT EXISTS gangs (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                nom         TEXT UNIQUE NOT NULL,
                tag         TEXT UNIQUE NOT NULL,
                chef_id     TEXT NOT NULL,
                couleur     INTEGER DEFAULT 16711680,
                solde       INTEGER DEFAULT 0,
                territoire  TEXT DEFAULT 'Aucun',
                description TEXT DEFAULT '',
                created_at  TEXT DEFAULT (datetime('now'))
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS gang_membres (
                gang_id     INTEGER NOT NULL,
                joueur_id   TEXT NOT NULL,
                grade       TEXT DEFAULT 'Recrue',
                joined_at   TEXT DEFAULT (datetime('now')),
                PRIMARY KEY (gang_id, joueur_id),
                FOREIGN KEY (gang_id) REFERENCES gangs(id)
            )
        """)
        # ── Missions journalières ────────────────────────────────────────────
        await db.execute("""
            CREATE TABLE IF NOT EXISTS missions (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                joueur_id   TEXT NOT NULL,
                type_mission TEXT NOT NULL,
                description TEXT NOT NULL,
                progres     INTEGER DEFAULT 0,
                objectif    INTEGER NOT NULL,
                recompense  INTEGER NOT NULL,
                complete    INTEGER DEFAULT 0,
                date_jour   TEXT DEFAULT (date('now'))
            )
        """)
        await db.commit()


# ────────────────────────────── JOUEURS ──────────────────────────────────────

async def get_joueur(discord_id: str):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM joueurs WHERE discord_id = ?", (discord_id,)
        ) as cur:
            return await cur.fetchone()


async def create_joueur(discord_id: str, nom: str):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO joueurs (discord_id, nom) VALUES (?, ?)",
            (discord_id, nom)
        )
        await db.commit()
    return await get_joueur(discord_id)


async def update_joueur(discord_id: str, **kwargs):
    if not kwargs:
        return
    fields = ", ".join(f"{k} = ?" for k in kwargs)
    values = list(kwargs.values()) + [discord_id]
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            f"UPDATE joueurs SET {fields} WHERE discord_id = ?", values
        )
        await db.commit()


async def get_or_create_joueur(discord_id: str, nom: str):
    j = await get_joueur(discord_id)
    if not j:
        j = await create_joueur(discord_id, nom)
    return j


# ────────────────────────────── INVENTAIRE ───────────────────────────────────

async def get_inventaire(joueur_id: str):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM inventaire WHERE joueur_id = ? AND quantite > 0",
            (joueur_id,)
        ) as cur:
            return await cur.fetchall()


async def ajouter_item(joueur_id: str, item_id: str, quantite: int = 1):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("""
            INSERT INTO inventaire (joueur_id, item_id, quantite)
            VALUES (?, ?, ?)
            ON CONFLICT(joueur_id, item_id)
            DO UPDATE SET quantite = quantite + excluded.quantite
        """, (joueur_id, item_id, quantite))
        await db.commit()


async def retirer_item(joueur_id: str, item_id: str, quantite: int = 1) -> bool:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT quantite FROM inventaire WHERE joueur_id = ? AND item_id = ?",
            (joueur_id, item_id)
        ) as cur:
            row = await cur.fetchone()
        if not row or row["quantite"] < quantite:
            return False
        await db.execute(
            "UPDATE inventaire SET quantite = quantite - ? WHERE joueur_id = ? AND item_id = ?",
            (quantite, joueur_id, item_id)
        )
        await db.commit()
        return True


async def poids_inventaire(joueur_id: str) -> float:
    items = await get_inventaire(joueur_id)
    total = 0.0
    for row in items:
        info = ITEMS_CATALOG.get(row["item_id"])
        if info:
            total += info["poids"] * row["quantite"]
    return round(total, 2)


# ────────────────────────────── SMS ──────────────────────────────────────────

async def envoyer_sms(de: str, a: str, message: str):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "INSERT INTO sms (de, a, message) VALUES (?, ?, ?)",
            (de, a, message)
        )
        await db.commit()


async def get_sms_recus(joueur_id: str, limit: int = 10):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM sms WHERE a = ? ORDER BY created_at DESC LIMIT ?",
            (joueur_id, limit)
        ) as cur:
            return await cur.fetchall()


async def get_sms_envoyes(joueur_id: str, limit: int = 10):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM sms WHERE de = ? ORDER BY created_at DESC LIMIT ?",
            (joueur_id, limit)
        ) as cur:
            return await cur.fetchall()


# ────────────────────────────── TRANSACTIONS ─────────────────────────────────

async def ajouter_transaction(joueur_id: str, type_: str, montant: int, desc: str = ""):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "INSERT INTO transactions (joueur_id, type, montant, description) VALUES (?,?,?,?)",
            (joueur_id, type_, montant, desc)
        )
        await db.commit()


async def get_transactions(joueur_id: str, limit: int = 10):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM transactions WHERE joueur_id = ? ORDER BY created_at DESC LIMIT ?",
            (joueur_id, limit)
        ) as cur:
            return await cur.fetchall()


# ────────────────────────────── INSTAGRAM ────────────────────────────────────

async def poster_instagram(auteur_id: str, contenu: str):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "INSERT INTO instagram_posts (auteur_id, contenu) VALUES (?,?)",
            (auteur_id, contenu)
        )
        await db.commit()


async def get_feed_instagram(limit: int = 5):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM instagram_posts ORDER BY created_at DESC LIMIT ?",
            (limit,)
        ) as cur:
            return await cur.fetchall()


async def liker_post(post_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("UPDATE instagram_posts SET likes = likes + 1 WHERE id = ?", (post_id,))
        await db.commit()


# ────────────────────────────── DARKCHAT ─────────────────────────────────────

async def poster_darkchat(auteur_id: str, pseudo_anon: str, message: str):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "INSERT INTO darkchat (auteur_id, pseudo_anon, message) VALUES (?,?,?)",
            (auteur_id, pseudo_anon, message)
        )
        await db.commit()


async def get_darkchat(limit: int = 10):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM darkchat ORDER BY created_at DESC LIMIT ?",
            (limit,)
        ) as cur:
            return await cur.fetchall()


# ────────────────────────────── POLICE MDT ───────────────────────────────────

async def creer_dossier(suspect_id: str, officier_id: str, motif: str, details: str = ""):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "INSERT INTO dossiers_police (suspect_id, officier_id, motif, details) VALUES (?,?,?,?)",
            (suspect_id, officier_id, motif, details)
        )
        await db.commit()


async def get_dossiers_suspect(suspect_id: str):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM dossiers_police WHERE suspect_id = ? ORDER BY created_at DESC",
            (suspect_id,)
        ) as cur:
            return await cur.fetchall()


async def creer_mandat(suspect_id: str, officier_id: str, raison: str):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "INSERT INTO mandats (suspect_id, officier_id, raison) VALUES (?,?,?)",
            (suspect_id, officier_id, raison)
        )
        await db.commit()


async def get_mandats_actifs(suspect_id: str):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM mandats WHERE suspect_id = ? AND actif = 1",
            (suspect_id,)
        ) as cur:
            return await cur.fetchall()


# ────────────────────────────── VÉHICULES ────────────────────────────────────

async def get_vehicules(owner_id: str):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM vehicules WHERE owner_id = ?", (owner_id,)
        ) as cur:
            return await cur.fetchall()


async def get_vehicule(vehicule_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM vehicules WHERE id = ?", (vehicule_id,)) as cur:
            return await cur.fetchone()


async def get_vehicule_by_plaque(plaque: str):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM vehicules WHERE plaque = ?", (plaque.upper(),)) as cur:
            return await cur.fetchone()


async def acheter_vehicule(owner_id: str, modele: str, plaque: str, couleur: str, valeur: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "INSERT INTO vehicules (owner_id, modele, plaque, couleur, valeur) VALUES (?,?,?,?,?)",
            (owner_id, modele, plaque.upper(), couleur, valeur)
        )
        await db.commit()


async def update_vehicule(vehicule_id: int, **kwargs):
    if not kwargs:
        return
    fields = ", ".join(f"{k} = ?" for k in kwargs)
    values = list(kwargs.values()) + [vehicule_id]
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(f"UPDATE vehicules SET {fields} WHERE id = ?", values)
        await db.commit()


async def supprimer_vehicule(vehicule_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("DELETE FROM vehicules WHERE id = ?", (vehicule_id,))
        await db.commit()


async def get_coffre_vehicule(vehicule_id: int) -> dict:
    v = await get_vehicule(vehicule_id)
    if not v:
        return {}
    import json
    return json.loads(v["coffre"] or "{}")


async def set_coffre_vehicule(vehicule_id: int, coffre: dict):
    import json
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("UPDATE vehicules SET coffre = ? WHERE id = ?", (json.dumps(coffre), vehicule_id))
        await db.commit()


# ────────────────────────────── MAISONS ──────────────────────────────────────

async def get_maison(owner_id: str):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM maisons WHERE owner_id = ?", (owner_id,)) as cur:
            return await cur.fetchone()


async def get_maison_by_id(maison_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM maisons WHERE id = ?", (maison_id,)) as cur:
            return await cur.fetchone()


async def acheter_maison(owner_id: str, adresse: str, valeur: int, loyer: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "INSERT INTO maisons (owner_id, adresse, valeur, loyer) VALUES (?,?,?,?)",
            (owner_id, adresse, valeur, loyer)
        )
        await db.commit()


async def update_maison(owner_id: str, **kwargs):
    if not kwargs:
        return
    fields = ", ".join(f"{k} = ?" for k in kwargs)
    values = list(kwargs.values()) + [owner_id]
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(f"UPDATE maisons SET {fields} WHERE owner_id = ?", values)
        await db.commit()


async def get_coffre_maison(owner_id: str) -> dict:
    m = await get_maison(owner_id)
    if not m:
        return {}
    import json
    return json.loads(m["coffre"] or "{}")


async def set_coffre_maison(owner_id: str, coffre: dict):
    import json
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("UPDATE maisons SET coffre = ? WHERE owner_id = ?", (json.dumps(coffre), owner_id))
        await db.commit()


async def get_toutes_maisons():
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM maisons ORDER BY valeur DESC") as cur:
            return await cur.fetchall()


# ────────────────────────────── GANGS ────────────────────────────────────────

async def get_gang(gang_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM gangs WHERE id = ?", (gang_id,)) as cur:
            return await cur.fetchone()


async def get_gang_by_nom(nom: str):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM gangs WHERE LOWER(nom) = LOWER(?)", (nom,)) as cur:
            return await cur.fetchone()


async def get_gang_du_joueur(joueur_id: str):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT g.*, gm.grade FROM gangs g
            JOIN gang_membres gm ON g.id = gm.gang_id
            WHERE gm.joueur_id = ?
        """, (joueur_id,)) as cur:
            return await cur.fetchone()


async def creer_gang(nom: str, tag: str, chef_id: str, couleur: int = 0xFF0000):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "INSERT INTO gangs (nom, tag, chef_id, couleur) VALUES (?,?,?,?)",
            (nom, tag.upper(), chef_id, couleur)
        )
        await db.commit()
    gang = await get_gang_by_nom(nom)
    # Chef est automatiquement Boss
    await rejoindre_gang(gang["id"], chef_id, "Boss")
    return gang


async def update_gang(gang_id: int, **kwargs):
    if not kwargs:
        return
    fields = ", ".join(f"{k} = ?" for k in kwargs)
    values = list(kwargs.values()) + [gang_id]
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(f"UPDATE gangs SET {fields} WHERE id = ?", values)
        await db.commit()


async def rejoindre_gang(gang_id: int, joueur_id: str, grade: str = "Recrue"):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO gang_membres (gang_id, joueur_id, grade) VALUES (?,?,?)",
            (gang_id, joueur_id, grade)
        )
        await db.commit()


async def quitter_gang(gang_id: int, joueur_id: str):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "DELETE FROM gang_membres WHERE gang_id = ? AND joueur_id = ?",
            (gang_id, joueur_id)
        )
        await db.commit()


async def get_membres_gang(gang_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT gm.*, j.nom FROM gang_membres gm JOIN joueurs j ON gm.joueur_id = j.discord_id WHERE gm.gang_id = ?",
            (gang_id,)
        ) as cur:
            return await cur.fetchall()


async def update_grade_membre(gang_id: int, joueur_id: str, grade: str):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "UPDATE gang_membres SET grade = ? WHERE gang_id = ? AND joueur_id = ?",
            (grade, gang_id, joueur_id)
        )
        await db.commit()


async def get_tous_gangs():
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT g.*, COUNT(gm.joueur_id) as nb_membres FROM gangs g LEFT JOIN gang_membres gm ON g.id = gm.gang_id GROUP BY g.id ORDER BY g.solde DESC") as cur:
            return await cur.fetchall()


# ────────────────────────────── MISSIONS ─────────────────────────────────────

async def get_missions_joueur(joueur_id: str):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM missions WHERE joueur_id = ? AND date_jour = date('now')",
            (joueur_id,)
        ) as cur:
            return await cur.fetchall()


async def creer_missions_journalieres(joueur_id: str, missions: list):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        for m in missions:
            await db.execute(
                "INSERT INTO missions (joueur_id, type_mission, description, objectif, recompense) VALUES (?,?,?,?,?)",
                (joueur_id, m["type"], m["description"], m["objectif"], m["recompense"])
            )
        await db.commit()


async def update_mission_progres(mission_id: int, progres: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "UPDATE missions SET progres = ?, complete = CASE WHEN ? >= objectif THEN 1 ELSE 0 END WHERE id = ?",
            (progres, progres, mission_id)
        )
        await db.commit()


async def compter_missions_completes(joueur_id: str) -> int:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        async with db.execute(
            "SELECT COUNT(*) FROM missions WHERE joueur_id = ? AND complete = 1",
            (joueur_id,)
        ) as cur:
            row = await cur.fetchone()
            return row[0] if row else 0
