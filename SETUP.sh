#!/bin/bash

# ═══════════════════════════════════════════════════════
#   IMPERIALE RP — Script d'installation automatique
#   Bot Discord + Panel Web
# ═══════════════════════════════════════════════════════

CYAN='\033[0;36m'
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
PURPLE='\033[0;35m'
NC='\033[0m'
BOLD='\033[1m'

echo ""
echo -e "${CYAN}${BOLD}╔══════════════════════════════════════════╗${NC}"
echo -e "${CYAN}${BOLD}║     🏙️   IMPERIALE RP — SETUP  v1.0     ║${NC}"
echo -e "${CYAN}${BOLD}║        Bot Discord + Panel Web           ║${NC}"
echo -e "${CYAN}${BOLD}╚══════════════════════════════════════════╝${NC}"
echo ""

# ── Aller dans le dossier du script ─────────────────────
cd "$(dirname "$0")"
echo -e "${GREEN}📁 Dossier : $(pwd)${NC}"
echo ""

# ── Vérifier Python ─────────────────────────────────────
echo -e "${BOLD}[1/5] Vérification de Python...${NC}"
if command -v python3 &>/dev/null; then
    PY=$(python3 --version)
    echo -e "${GREEN}✅ $PY trouvé${NC}"
else
    echo -e "${RED}❌ Python3 non trouvé. Installe-le sur python.org${NC}"
    read -p "Appuie sur Entrée pour quitter..."
    exit 1
fi

# ── Installer les dépendances ────────────────────────────
echo ""
echo -e "${BOLD}[2/5] Installation des dépendances...${NC}"
pip3 install -r requirements.txt --quiet 2>&1
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ discord.py, aiosqlite, python-dotenv, Flask installés${NC}"
else
    echo -e "${YELLOW}⚠️  Essai avec pip...${NC}"
    pip install -r requirements.txt --quiet
fi

# ── Créer le fichier .env ────────────────────────────────
echo ""
echo -e "${BOLD}[3/5] Configuration du token Discord...${NC}"
echo ""

if [ -f ".env" ] && grep -q "DISCORD_TOKEN=" .env && ! grep -q "ton_token_discord_ici" .env; then
    echo -e "${GREEN}✅ Fichier .env déjà configuré.${NC}"
else
    echo -e "${YELLOW}┌─────────────────────────────────────────────────────────┐${NC}"
    echo -e "${YELLOW}│  Va sur : discord.com/developers/applications            │${NC}"
    echo -e "${YELLOW}│  → Sélectionne ton app → Bot → Reset Token → Copie-le   │${NC}"
    echo -e "${YELLOW}└─────────────────────────────────────────────────────────┘${NC}"
    echo ""
    read -p "  Colle ton token Discord ici : " TOKEN

    if [ -z "$TOKEN" ]; then
        echo -e "${RED}❌ Token vide. Relance le script quand tu as le token.${NC}"
        read -p "Appuie sur Entrée pour quitter..."
        exit 1
    fi

    echo "DISCORD_TOKEN=$TOKEN" > .env
    echo -e "${GREEN}✅ Fichier .env créé.${NC}"
fi

# ── Préparer les dossiers ────────────────────────────────
echo ""
echo -e "${BOLD}[4/5] Préparation des dossiers...${NC}"
mkdir -p data
mkdir -p panel/static
echo -e "${GREEN}✅ Dossiers data/ et panel/static/ prêts${NC}"

# ── Choisir quoi lancer ──────────────────────────────────
echo ""
echo -e "${BOLD}[5/5] Que veux-tu lancer ?${NC}"
echo ""
echo -e "  ${CYAN}[1]${NC} 🤖  Bot Discord uniquement"
echo -e "  ${CYAN}[2]${NC} 🌐  Panel Web uniquement  (http://localhost:5000)"
echo -e "  ${CYAN}[3]${NC} 🚀  Les deux (bot + panel en arrière-plan)"
echo ""
read -p "  Ton choix [1/2/3] : " CHOIX

case "$CHOIX" in

  1)
    echo ""
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${CYAN}  🤖 Lancement du bot Discord...${NC}"
    echo -e "${CYAN}  Ctrl+C pour arrêter${NC}"
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo ""
    python3 bot.py
    ;;

  2)
    echo ""
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${CYAN}  🌐 Lancement du Panel Web...${NC}"
    echo -e "${CYAN}  Ouvre : http://localhost:5000${NC}"
    echo -e "${CYAN}  Ctrl+C pour arrêter${NC}"
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo ""
    echo -e "${YELLOW}  Mot de passe admin par défaut : admin1234${NC}"
    echo -e "${YELLOW}  (Change ADMIN_PASSWORD dans panel/app.py !)${NC}"
    echo ""
    python3 panel/app.py
    ;;

  3)
    echo ""
    echo -e "${PURPLE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${PURPLE}  🚀 Lancement Bot + Panel...${NC}"
    echo -e "${PURPLE}  Panel  → http://localhost:5000${NC}"
    echo -e "${PURPLE}  Ctrl+C pour tout arrêter${NC}"
    echo -e "${PURPLE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo ""
    echo -e "${YELLOW}  Mot de passe admin par défaut : admin1234${NC}"
    echo -e "${YELLOW}  (Change ADMIN_PASSWORD dans panel/app.py !)${NC}"
    echo ""

    # Lancer le panel en arrière-plan
    python3 panel/app.py &
    PANEL_PID=$!
    echo -e "${GREEN}✅ Panel lancé (PID: $PANEL_PID) → http://localhost:5000${NC}"
    sleep 1

    # Lancer le bot au premier plan
    echo -e "${GREEN}✅ Lancement du bot Discord...${NC}"
    echo ""
    python3 bot.py

    # Quand le bot s'arrête, arrêter le panel aussi
    kill $PANEL_PID 2>/dev/null
    ;;

  *)
    echo -e "${RED}❌ Choix invalide. Relance le script.${NC}"
    exit 1
    ;;
esac

echo ""
echo -e "${RED}Le processus s'est arrêté.${NC}"
read -p "Appuie sur Entrée pour fermer..."
