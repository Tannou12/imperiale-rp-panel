#!/bin/bash
# Déploie le panel Imperiale RP sur Railway (lien permanent gratuit)

cd "$(dirname "$0")"

echo ""
echo "╔══════════════════════════════════════════╗"
echo "║   🚀  IMPERIALE RP — Deploy Railway      ║"
echo "╚══════════════════════════════════════════╝"
echo ""

# ── Installer Railway CLI ────────────────────────────────────
echo "[1/4] Installation de Railway CLI..."

# Méthode 1 : déjà installé ?
if command -v railway &>/dev/null; then
    echo "✅ Railway CLI déjà présent : $(railway --version)"

# Méthode 2 : Homebrew (le plus fiable sur macOS)
elif command -v brew &>/dev/null; then
    echo "   → Installation via Homebrew..."
    brew install railway
    echo "✅ Railway installé via Homebrew"

# Méthode 3 : télécharger le binaire directement depuis GitHub
else
    echo "   → Téléchargement du binaire Railway..."
    ARCH=$(uname -m)
    if [ "$ARCH" = "arm64" ]; then
        BINARY_URL="https://github.com/railwayapp/cli/releases/latest/download/railway-macos-arm64"
    else
        BINARY_URL="https://github.com/railwayapp/cli/releases/latest/download/railway-macos-x86_64"
    fi

    mkdir -p "$HOME/.railway/bin"
    curl -fsSL "$BINARY_URL" -o "$HOME/.railway/bin/railway"
    chmod +x "$HOME/.railway/bin/railway"
    export PATH="$HOME/.railway/bin:$PATH"
    echo "✅ Railway téléchargé"
fi

# S'assurer que railway est dans le PATH
export PATH="$HOME/.railway/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"

if ! command -v railway &>/dev/null; then
    echo "❌ Railway CLI introuvable après installation."
    echo ""
    echo "   Installe Homebrew d'abord : https://brew.sh"
    echo "   Puis relance ce script."
    read -p "Appuie sur Entrée pour fermer..."
    exit 1
fi

echo ""

# ── Initialiser git ──────────────────────────────────────────
echo "[2/4] Préparation du projet git..."

if [ ! -d ".git" ]; then
    git init --quiet
    git add .
    git commit -m "Imperiale RP — initial deploy" --quiet
    echo "✅ Projet initialisé"
else
    git add .
    git commit -m "Update deploy" --quiet 2>/dev/null || echo "   (rien à committer)"
    echo "✅ Projet à jour"
fi
echo ""

# ── Connexion Railway ────────────────────────────────────────
echo "[3/4] Connexion à Railway..."
echo "   → Ton navigateur va s'ouvrir"
echo "   → Connecte-toi avec GitHub ou email"
echo "   → Reviens ici une fois connecté"
echo ""

railway login

if [ $? -ne 0 ]; then
    echo "❌ Connexion échouée. Réessaie."
    read -p "Appuie sur Entrée pour fermer..."
    exit 1
fi

echo "✅ Connecté à Railway !"
echo ""

# ── Déploiement ──────────────────────────────────────────────
echo "[4/4] Déploiement... (peut prendre 2-3 minutes)"
echo ""

railway up --detach

echo ""
sleep 5
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  ✅  DÉPLOYÉ !"
echo ""
echo "  Ton URL permanente :"
railway domain 2>/dev/null || echo "  → Ouvre https://railway.app/dashboard pour voir ton lien"
echo ""
echo "  🔑 Admin : ID=admin | MDP=admin1234"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
read -p "Appuie sur Entrée pour fermer..."
