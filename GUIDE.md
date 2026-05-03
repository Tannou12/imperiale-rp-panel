# 🏙️ Imperiale RP — Bot Discord

Bot RP complet pour serveur Discord GTA RP.

---

## Installation

### 1. Prérequis
- Python 3.10+
- Un bot Discord avec les intents **Message Content** et **Server Members** activés

### 2. Setup
```bash
# Clone / copie le dossier imperiale-bot
cd imperiale-bot

# Installe les dépendances
pip install -r requirements.txt

# Configure le token
cp .env.example .env
# Édite .env et colle ton DISCORD_TOKEN
```

### 3. Lancement
```bash
python bot.py
```

---

## Commandes Slash

| Commande | Description |
|---|---|
| `/telephone` | 📱 Smartphone RP (SMS, Wallet, Crypto, Instagram, DarkChat) |
| `/inventaire` | 🎒 Sac visuel avec items et besoins RP |
| `/metier` | 💼 Tablette pro selon ton métier |
| `/actions` | ⚡ Braquages, vols, drogues |
| `/virer @joueur montant` | 💸 Virer du cash |
| `/donner_argent @joueur montant` | 💵 Don de cash |
| `/changer_metier` | 🔄 Choisir son métier |
| `/salaire` | 💵 Percevoir son salaire |
| `/prison` | ⛓️ Statut en prison |

### Commandes Admin
| Commande | Description |
|---|---|
| `/admin_item @joueur item_id quantite` | Donner un item |
| `/admin_argent @joueur montant type` | Donner de l'argent |
| `/admin_metier @joueur metier_id` | Changer le métier |

---

## Métiers disponibles
- `citoyen` — Aucune tablette
- `police` — MDT (dossiers, mandats, amendes, prison)
- `ambulance` — Tablette SAMU (soins, prescriptions)
- `mecanicien` — Réparations et modifications
- `taxi` — Courses et stats
- `banquier` — (extensible)
- `dealer` — Attribué par admin uniquement

---

## Canal police
Crée un canal `#radio-police` pour recevoir les alertes automatiques lors des braquages, vols et trafics de drogue.

---

## Mini-jeux inclus
- **Vol à la tire** : 5 poches, 1 bonne — choix rapide
- **Braquages** : Code à 4 chiffres style Mastermind (3 tentatives)
- **Drogues** : Séquence de boutons colorés 🔴🟡🟢🔵

---

## Structure des fichiers
```
imperiale-bot/
├── bot.py              ← Entry point
├── config.py           ← Config & données
├── database.py         ← SQLite (aiosqlite)
├── requirements.txt
├── .env                ← Token (à créer)
└── cogs/
    ├── telephone.py    ← /telephone
    ├── inventaire.py   ← /inventaire
    ├── metier.py       ← /metier
    └── actions.py      ← /actions
```

---

## Rechargement à chaud (owner uniquement)
```
!reload telephone
!reload actions
!sync
```
