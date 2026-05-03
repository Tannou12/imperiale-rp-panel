#!/bin/bash
# Double-clique sur ce fichier pour lancer le panel Imperiale RP

cd "$(dirname "$0")"

echo ""
echo "╔══════════════════════════════════════╗"
echo "║   🏙️  IMPERIALE RP — Panel Web       ║"
echo "╚══════════════════════════════════════╝"
echo ""

# Installer les dépendances si besoin
pip3 install Flask python-dotenv --quiet 2>/dev/null || pip3 install Flask python-dotenv --quiet --break-system-packages 2>/dev/null || true

# Créer le dossier data si besoin
mkdir -p data panel/static

# Lancer le panel
echo "✅ Panel en cours de démarrage..."
echo "✅ Ouvre ton navigateur sur : http://localhost:5000"
echo ""
echo "   Connexion ADMIN  →  ID: admin  |  Mot de passe: admin1234"
echo "   Connexion JOUEUR →  Ton ID Discord (sans mot de passe)"
echo ""
echo "   Ctrl+C pour arrêter"
echo ""

python3 panel/app.py
