#!/bin/bash
# Lance le panel + crée un lien public via localhost.run (SSH, sans compte)

cd "$(dirname "$0")"

echo ""
echo "╔══════════════════════════════════════════════╗"
echo "║   🌐  IMPERIALE RP — Lien Public             ║"
echo "╚══════════════════════════════════════════════╝"
echo ""

# Tuer tout ce qui tourne sur le port 5000
echo "🔄 Arrêt des instances précédentes..."
lsof -ti:5000 | xargs kill -9 2>/dev/null || true
sleep 1

# Installer les dépendances Flask si besoin
echo "⏳ Vérification des dépendances..."
pip3 install Flask python-dotenv --quiet 2>/dev/null || \
pip3 install Flask python-dotenv --quiet --break-system-packages 2>/dev/null || true

mkdir -p data

echo ""
echo "🚀 Démarrage du panel sur le port 5000..."
export PYTHONPATH="$(pwd):$PYTHONPATH"
python3 panel/app.py &
FLASK_PID=$!
sleep 3

# Vérifier que Flask est bien démarré
if ! lsof -ti:5000 >/dev/null 2>&1; then
    echo "❌ ERREUR : Flask n'a pas démarré sur le port 5000"
    echo "   Vérifie les logs ci-dessus pour voir l'erreur."
    exit 1
fi

echo "✅ Panel OK (PID: $FLASK_PID) → http://localhost:5000"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  🔑 Admin : ID=admin | MDP=admin1234"
echo "  ⏹  Ctrl+C pour tout arrêter"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "⏳ Création du tunnel public..."
echo "   Ton lien https:// apparaît dans quelques secondes..."
echo ""

# Fonction de nettoyage
cleanup() {
    echo ""
    echo "🛑 Arrêt du panel..."
    kill $FLASK_PID 2>/dev/null
    exit 0
}
trap cleanup INT TERM

# Tunnel SSH localhost.run
ssh -o StrictHostKeyChecking=no \
    -o ServerAliveInterval=60 \
    -o ServerAliveCountMax=5 \
    -R 80:localhost:5000 \
    nokey@localhost.run 2>&1

kill $FLASK_PID 2>/dev/null
