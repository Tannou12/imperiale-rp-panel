"""
Imperiale RP — Cog /garage
Système de véhicules : achat, vente, coffre voiture, assurance, plaque perso
"""
import discord
from discord import app_commands
from discord.ext import commands
import random
import json

import database as db
from config import COLOR_MAIN, COLOR_SUCCESS, COLOR_ERROR, COLOR_GOLD, ITEMS_CATALOG

# ── Catalogue véhicules ────────────────────────────────────────────────────────
VEHICULES_CATALOGUE = {
    # Citadines
    "sultan":     {"nom": "Sultan RS",     "emoji": "🚗", "cat": "Citadine",   "prix": 25000,  "vitesse": "⭐⭐⭐",   "coffre_max": 10},
    "kuruma":     {"nom": "Kuruma",        "emoji": "🚗", "cat": "Citadine",   "prix": 45000,  "vitesse": "⭐⭐⭐⭐",  "coffre_max": 8},
    # Sportives
    "zentorno":   {"nom": "Zentorno",      "emoji": "🏎️", "cat": "Sportive",   "prix": 120000, "vitesse": "⭐⭐⭐⭐⭐", "coffre_max": 5},
    "t20":        {"nom": "T20",           "emoji": "🏎️", "cat": "Sportive",   "prix": 180000, "vitesse": "⭐⭐⭐⭐⭐", "coffre_max": 4},
    # SUV
    "baller":     {"nom": "Baller",        "emoji": "🚙", "cat": "SUV",        "prix": 55000,  "vitesse": "⭐⭐⭐",   "coffre_max": 15},
    "insurgent":  {"nom": "Insurgent",     "emoji": "🚙", "cat": "SUV",        "prix": 200000, "vitesse": "⭐⭐⭐",   "coffre_max": 20},
    # Motos
    "akuma":      {"nom": "Akuma",         "emoji": "🏍️", "cat": "Moto",       "prix": 15000,  "vitesse": "⭐⭐⭐⭐",  "coffre_max": 3},
    "bati":       {"nom": "Bati 801",      "emoji": "🏍️", "cat": "Moto",       "prix": 22000,  "vitesse": "⭐⭐⭐⭐⭐", "coffre_max": 3},
    # Utilitaires
    "boxville":   {"nom": "Boxville",      "emoji": "🚐", "cat": "Utilitaire", "prix": 12000,  "vitesse": "⭐⭐",    "coffre_max": 30},
    "burrito":    {"nom": "Burrito",       "emoji": "🚐", "cat": "Utilitaire", "prix": 18000,  "vitesse": "⭐⭐",    "coffre_max": 25},
    # Luxe
    "entity":     {"nom": "Entity XF",    "emoji": "💎", "cat": "Luxe",       "prix": 350000, "vitesse": "⭐⭐⭐⭐⭐", "coffre_max": 6},
    "cognoscenti":{"nom": "Cognoscenti",   "emoji": "💎", "cat": "Luxe",       "prix": 280000, "vitesse": "⭐⭐⭐⭐",  "coffre_max": 10},
}

COULEURS_DISPO = ["Noire", "Blanche", "Rouge", "Bleue", "Verte", "Jaune", "Orange", "Grise", "Violette", "Rose"]

ASSURANCE_COUT = 5000  # par véhicule


def poids_coffre_vehicule(coffre: dict) -> float:
    total = 0.0
    for item_id, qty in coffre.items():
        info = ITEMS_CATALOG.get(item_id)
        if info:
            total += info["poids"] * qty
    return round(total, 2)


# ─────────────────────────────────────────────────────────────────────────────
#  VUE GARAGE PRINCIPALE
# ─────────────────────────────────────────────────────────────────────────────
class GarageView(discord.ui.View):
    def __init__(self, joueur_id: str, joueur_nom: str, vehicules: list):
        super().__init__(timeout=120)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom
        self.vehicules = vehicules
        if vehicules:
            self.add_item(VehiculeSelect(joueur_id, joueur_nom, vehicules))

    def _embed(self):
        embed = discord.Embed(title=f"🚗 Garage — {self.joueur_nom}", color=COLOR_MAIN)
        if not self.vehicules:
            embed.description = "*Ton garage est vide. Achète un véhicule avec le bouton ci-dessous.*"
        else:
            for v in self.vehicules:
                info = VEHICULES_CATALOGUE.get(v["modele"], {})
                assurance = "✅ Assuré" if v["assure"] else "❌ Non assuré"
                embed.add_field(
                    name=f"{info.get('emoji','🚗')} {info.get('nom', v['modele'])} — `{v['plaque']}`",
                    value=(
                        f"🎨 {v['couleur']} | {assurance}\n"
                        f"⛽ Carburant : {v['carburant']}% | 💰 Valeur : ${v['valeur']:,}"
                    ),
                    inline=False
                )
        embed.set_footer(text=f"🚗 {len(self.vehicules)} véhicule(s) dans le garage")
        return embed

    @discord.ui.button(label="🛒 Concessionnaire", style=discord.ButtonStyle.primary, row=1)
    async def concessionnaire(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = build_catalogue_embed()
        view = ConcessionnaireView(self.joueur_id, self.joueur_nom)
        await interaction.response.edit_message(embed=embed, view=view)

    @discord.ui.button(label="🔄 Actualiser", style=discord.ButtonStyle.grey, row=1)
    async def actualiser(self, interaction: discord.Interaction, button: discord.ui.Button):
        vehicules = await db.get_vehicules(self.joueur_id)
        view = GarageView(self.joueur_id, self.joueur_nom, vehicules)
        await interaction.response.edit_message(embed=view._embed(), view=view)


class VehiculeSelect(discord.ui.Select):
    def __init__(self, joueur_id, joueur_nom, vehicules):
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom
        options = []
        for v in vehicules[:25]:
            info = VEHICULES_CATALOGUE.get(v["modele"], {})
            options.append(discord.SelectOption(
                label=f"{info.get('nom', v['modele'])} — {v['plaque']}",
                value=str(v["id"]),
                emoji=info.get("emoji", "🚗"),
                description=f"{'Assuré' if v['assure'] else 'Non assuré'} | {v['couleur']} | ${v['valeur']:,}"
            ))
        super().__init__(placeholder="Gérer un véhicule...", options=options)

    async def callback(self, interaction: discord.Interaction):
        vid = int(self.values[0])
        v = await db.get_vehicule(vid)
        if not v or v["owner_id"] != self.joueur_id:
            await interaction.response.send_message("❌ Véhicule introuvable.", ephemeral=True)
            return
        embed = build_vehicule_embed(v)
        view = VehiculeDetailView(self.joueur_id, self.joueur_nom, vid)
        await interaction.response.edit_message(embed=embed, view=view)


def build_vehicule_embed(v) -> discord.Embed:
    info = VEHICULES_CATALOGUE.get(v["modele"], {})
    coffre = json.loads(v["coffre"] or "{}")
    poids = poids_coffre_vehicule(coffre)
    coffre_max = info.get("coffre_max", 10)
    embed = discord.Embed(
        title=f"{info.get('emoji','🚗')} {info.get('nom', v['modele'])}",
        color=COLOR_GOLD
    )
    embed.add_field(name="🪪 Plaque", value=f"`{v['plaque']}`", inline=True)
    embed.add_field(name="🎨 Couleur", value=v["couleur"], inline=True)
    embed.add_field(name="🛡️ Assurance", value="✅ Oui" if v["assure"] else "❌ Non", inline=True)
    embed.add_field(name="⛽ Carburant", value=f"{v['carburant']}%", inline=True)
    embed.add_field(name="💰 Valeur", value=f"${v['valeur']:,}", inline=True)
    embed.add_field(name="🎯 Vitesse", value=info.get("vitesse", "?"), inline=True)
    embed.add_field(
        name=f"📦 Coffre ({poids}/{coffre_max} kg)",
        value="\n".join(
            f"{ITEMS_CATALOG.get(k, {}).get('emoji','📦')} {ITEMS_CATALOG.get(k, {}).get('nom', k)} x{qty}"
            for k, qty in coffre.items()
        ) or "*Vide*",
        inline=False
    )
    return embed


# ─────────────────────────────────────────────────────────────────────────────
#  VUE DÉTAIL VÉHICULE
# ─────────────────────────────────────────────────────────────────────────────
class VehiculeDetailView(discord.ui.View):
    def __init__(self, joueur_id, joueur_nom, vehicule_id):
        super().__init__(timeout=120)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom
        self.vehicule_id = vehicule_id

    @discord.ui.button(label="🛡️ Assurer", style=discord.ButtonStyle.success, row=0)
    async def assurer(self, interaction: discord.Interaction, button: discord.ui.Button):
        v = await db.get_vehicule(self.vehicule_id)
        if v["assure"]:
            await interaction.response.send_message("✅ Véhicule déjà assuré.", ephemeral=True)
            return
        joueur = await db.get_joueur(self.joueur_id)
        if joueur["argent_cash"] < ASSURANCE_COUT:
            await interaction.response.send_message(f"❌ Il te faut `${ASSURANCE_COUT:,}` pour assurer.", ephemeral=True)
            return
        await db.update_joueur(self.joueur_id, argent_cash=joueur["argent_cash"] - ASSURANCE_COUT)
        await db.update_vehicule(self.vehicule_id, assure=1)
        await db.ajouter_transaction(self.joueur_id, "depense", ASSURANCE_COUT, f"Assurance {v['plaque']}")
        await interaction.response.send_message(f"✅ Véhicule `{v['plaque']}` assuré pour `${ASSURANCE_COUT:,}`.", ephemeral=True)

    @discord.ui.button(label="📦 Coffre", style=discord.ButtonStyle.secondary, row=0)
    async def coffre(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(CoffreVehiculeModal(self.joueur_id, self.vehicule_id))

    @discord.ui.button(label="⛽ Faire le plein", style=discord.ButtonStyle.secondary, row=0)
    async def plein(self, interaction: discord.Interaction, button: discord.ui.Button):
        v = await db.get_vehicule(self.vehicule_id)
        manque = 100 - v["carburant"]
        if manque == 0:
            await interaction.response.send_message("⛽ Plein déjà fait.", ephemeral=True)
            return
        cout = manque * 10
        joueur = await db.get_joueur(self.joueur_id)
        if joueur["argent_cash"] < cout:
            await interaction.response.send_message(f"❌ Il te faut `${cout}` pour faire le plein.", ephemeral=True)
            return
        await db.update_joueur(self.joueur_id, argent_cash=joueur["argent_cash"] - cout)
        await db.update_vehicule(self.vehicule_id, carburant=100)
        await db.ajouter_transaction(self.joueur_id, "depense", cout, f"Carburant {v['plaque']}")
        await interaction.response.send_message(f"⛽ Plein fait — `${cout}` dépensés.", ephemeral=True)

    @discord.ui.button(label="💸 Vendre", style=discord.ButtonStyle.danger, row=1)
    async def vendre(self, interaction: discord.Interaction, button: discord.ui.Button):
        v = await db.get_vehicule(self.vehicule_id)
        prix_revente = int(v["valeur"] * 0.7)
        view = ConfirmVenteView(self.joueur_id, self.joueur_nom, self.vehicule_id, prix_revente)
        embed = discord.Embed(
            title="💸 Confirmer la vente",
            description=f"Vendre `{v['plaque']}` pour **${prix_revente:,}** (70% de la valeur) ?",
            color=COLOR_ERROR
        )
        await interaction.response.edit_message(embed=embed, view=view)

    @discord.ui.button(label="↩️ Garage", style=discord.ButtonStyle.grey, row=1)
    async def retour(self, interaction: discord.Interaction, button: discord.ui.Button):
        vehicules = await db.get_vehicules(self.joueur_id)
        view = GarageView(self.joueur_id, self.joueur_nom, vehicules)
        await interaction.response.edit_message(embed=view._embed(), view=view)


class CoffreVehiculeModal(discord.ui.Modal, title="📦 Coffre du véhicule"):
    action = discord.ui.TextInput(label="Action (deposer / retirer)", max_length=10, default="deposer")
    item_id = discord.ui.TextInput(label="Item ID (ex: bandage, pistolet)", max_length=30)
    quantite = discord.ui.TextInput(label="Quantité", max_length=3, default="1")

    def __init__(self, joueur_id, vehicule_id):
        super().__init__()
        self.joueur_id = joueur_id
        self.vehicule_id = vehicule_id

    async def on_submit(self, interaction: discord.Interaction):
        action = self.action.value.lower().strip()
        item_id = self.item_id.value.lower().strip()
        try:
            qty = int(self.quantite.value)
            assert qty > 0
        except (ValueError, AssertionError):
            await interaction.response.send_message("❌ Quantité invalide.", ephemeral=True)
            return

        if item_id not in ITEMS_CATALOG:
            await interaction.response.send_message(f"❌ Item `{item_id}` inconnu.", ephemeral=True)
            return

        v = await db.get_vehicule(self.vehicule_id)
        info_item = ITEMS_CATALOG[item_id]
        info_veh = VEHICULES_CATALOGUE.get(v["modele"], {})
        coffre = json.loads(v["coffre"] or "{}")
        poids_actuel = poids_coffre_vehicule(coffre)
        coffre_max = info_veh.get("coffre_max", 10)

        if action == "deposer":
            poids_ajout = info_item["poids"] * qty
            if poids_actuel + poids_ajout > coffre_max:
                await interaction.response.send_message(f"❌ Coffre plein ! ({poids_actuel}/{coffre_max} kg)", ephemeral=True)
                return
            if not await db.retirer_item(self.joueur_id, item_id, qty):
                await interaction.response.send_message("❌ Tu n'as pas assez de cet item.", ephemeral=True)
                return
            coffre[item_id] = coffre.get(item_id, 0) + qty
            await db.set_coffre_vehicule(self.vehicule_id, coffre)
            await interaction.response.send_message(
                f"✅ `{qty}x {info_item['emoji']} {info_item['nom']}` déposé dans le coffre.", ephemeral=True
            )
        elif action == "retirer":
            if coffre.get(item_id, 0) < qty:
                await interaction.response.send_message("❌ Pas assez dans le coffre.", ephemeral=True)
                return
            coffre[item_id] -= qty
            if coffre[item_id] <= 0:
                del coffre[item_id]
            await db.set_coffre_vehicule(self.vehicule_id, coffre)
            await db.ajouter_item(self.joueur_id, item_id, qty)
            await interaction.response.send_message(
                f"✅ `{qty}x {info_item['emoji']} {info_item['nom']}` récupéré du coffre.", ephemeral=True
            )
        else:
            await interaction.response.send_message("❌ Action invalide (deposer / retirer).", ephemeral=True)


class ConfirmVenteView(discord.ui.View):
    def __init__(self, joueur_id, joueur_nom, vehicule_id, prix):
        super().__init__(timeout=30)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom
        self.vehicule_id = vehicule_id
        self.prix = prix

    @discord.ui.button(label="✅ Confirmer", style=discord.ButtonStyle.danger)
    async def confirmer(self, interaction: discord.Interaction, button: discord.ui.Button):
        joueur = await db.get_joueur(self.joueur_id)
        await db.update_joueur(self.joueur_id, argent_cash=joueur["argent_cash"] + self.prix)
        await db.ajouter_transaction(self.joueur_id, "gain", self.prix, "Vente véhicule")
        await db.supprimer_vehicule(self.vehicule_id)
        embed = discord.Embed(
            title="✅ Véhicule vendu",
            description=f"Tu as reçu `${self.prix:,}` en cash.",
            color=COLOR_SUCCESS
        )
        vehicules = await db.get_vehicules(self.joueur_id)
        view = GarageView(self.joueur_id, self.joueur_nom, vehicules)
        await interaction.response.edit_message(embed=view._embed(), view=view)

    @discord.ui.button(label="❌ Annuler", style=discord.ButtonStyle.grey)
    async def annuler(self, interaction: discord.Interaction, button: discord.ui.Button):
        vehicules = await db.get_vehicules(self.joueur_id)
        view = GarageView(self.joueur_id, self.joueur_nom, vehicules)
        await interaction.response.edit_message(embed=view._embed(), view=view)


# ─────────────────────────────────────────────────────────────────────────────
#  CONCESSIONNAIRE
# ─────────────────────────────────────────────────────────────────────────────
def build_catalogue_embed() -> discord.Embed:
    embed = discord.Embed(title="🏪 Concessionnaire Imperiale", color=COLOR_GOLD)
    cats: dict[str, list] = {}
    for k, v in VEHICULES_CATALOGUE.items():
        cats.setdefault(v["cat"], []).append((k, v))
    for cat, liste in cats.items():
        lignes = "\n".join(
            f"{v['emoji']} **{v['nom']}** — `${v['prix']:,}` | {v['vitesse']}"
            for _, v in liste
        )
        embed.add_field(name=f"🏷️ {cat}", value=lignes, inline=False)
    return embed


class ConcessionnaireView(discord.ui.View):
    def __init__(self, joueur_id, joueur_nom):
        super().__init__(timeout=120)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom
        options = [
            discord.SelectOption(
                label=f"{v['nom']} — ${v['prix']:,}",
                value=k,
                emoji=v["emoji"],
                description=f"{v['cat']} | Vitesse: {v['vitesse']} | Coffre: {v['coffre_max']}kg"
            )
            for k, v in VEHICULES_CATALOGUE.items()
        ]
        select = discord.ui.Select(placeholder="Choisir un véhicule...", options=options[:25])
        select.callback = self._acheter_callback
        self.add_item(select)

    async def _acheter_callback(self, interaction: discord.Interaction):
        modele = interaction.data["values"][0]
        await interaction.response.send_modal(AchatVehiculeModal(self.joueur_id, self.joueur_nom, modele))

    @discord.ui.button(label="↩️ Garage", style=discord.ButtonStyle.grey, row=1)
    async def retour(self, interaction: discord.Interaction, button: discord.ui.Button):
        vehicules = await db.get_vehicules(self.joueur_id)
        view = GarageView(self.joueur_id, self.joueur_nom, vehicules)
        await interaction.response.edit_message(embed=view._embed(), view=view)


class AchatVehiculeModal(discord.ui.Modal, title="🚗 Acheter un véhicule"):
    plaque = discord.ui.TextInput(
        label="Plaque d'immatriculation (6 caractères)",
        min_length=3, max_length=8,
        placeholder="ex: IMP-007"
    )
    couleur = discord.ui.TextInput(
        label="Couleur",
        placeholder="Noire, Blanche, Rouge, Bleue, Verte...",
        max_length=20,
        default="Noire"
    )

    def __init__(self, joueur_id, joueur_nom, modele):
        super().__init__()
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom
        self.modele = modele

    async def on_submit(self, interaction: discord.Interaction):
        info = VEHICULES_CATALOGUE[self.modele]
        plaque = self.plaque.value.upper().strip()
        couleur = self.couleur.value.strip().capitalize()

        if couleur not in COULEURS_DISPO:
            couleur = "Noire"

        # Vérif plaque unique
        existing = await db.get_vehicule_by_plaque(plaque)
        if existing:
            await interaction.response.send_message("❌ Cette plaque est déjà prise.", ephemeral=True)
            return

        joueur = await db.get_joueur(self.joueur_id)
        total = joueur["argent_cash"] + joueur["argent_banque"]
        if total < info["prix"]:
            await interaction.response.send_message(
                f"❌ Fonds insuffisants. Il te faut `${info['prix']:,}`.", ephemeral=True
            )
            return

        # Débit priorité cash puis banque
        cash = joueur["argent_cash"]
        banque = joueur["argent_banque"]
        if cash >= info["prix"]:
            await db.update_joueur(self.joueur_id, argent_cash=cash - info["prix"])
        else:
            reste = info["prix"] - cash
            await db.update_joueur(self.joueur_id, argent_cash=0, argent_banque=banque - reste)

        await db.acheter_vehicule(self.joueur_id, self.modele, plaque, couleur, info["prix"])
        await db.ajouter_transaction(self.joueur_id, "depense", info["prix"], f"Achat {info['nom']} {plaque}")

        embed = discord.Embed(
            title=f"🎉 Nouveau véhicule !",
            description=f"{info['emoji']} **{info['nom']}** | `{plaque}` | {couleur}",
            color=COLOR_SUCCESS
        )
        embed.add_field(name="💰 Prix payé", value=f"`${info['prix']:,}`", inline=True)
        embed.add_field(name="💡 Conseil", value="N'oublie pas de prendre l'assurance !", inline=True)
        await interaction.response.send_message(embed=embed, ephemeral=True)


# ─────────────────────────────────────────────────────────────────────────────
#  COG
# ─────────────────────────────────────────────────────────────────────────────
class GarageCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="garage", description="🚗 Ouvre ton garage")
    async def garage(self, interaction: discord.Interaction):
        await db.get_or_create_joueur(str(interaction.user.id), interaction.user.display_name)
        vehicules = await db.get_vehicules(str(interaction.user.id))
        view = GarageView(str(interaction.user.id), interaction.user.display_name, vehicules)
        await interaction.response.send_message(embed=view._embed(), view=view, ephemeral=True)

    @app_commands.command(name="verif_plaque", description="🔍 Vérifier le propriétaire d'une plaque")
    @app_commands.describe(plaque="Numéro de plaque")
    async def verif_plaque(self, interaction: discord.Interaction, plaque: str):
        v = await db.get_vehicule_by_plaque(plaque)
        if not v:
            await interaction.response.send_message("❌ Plaque introuvable.", ephemeral=True)
            return
        owner = await db.get_joueur(v["owner_id"])
        info = VEHICULES_CATALOGUE.get(v["modele"], {})
        embed = discord.Embed(title=f"🔍 Plaque `{v['plaque']}`", color=COLOR_MAIN)
        embed.add_field(name="🚗 Véhicule", value=info.get("nom", v["modele"]), inline=True)
        embed.add_field(name="👤 Propriétaire", value=owner["nom"] if owner else "Inconnu", inline=True)
        embed.add_field(name="🛡️ Assuré", value="✅" if v["assure"] else "❌", inline=True)
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot):
    await bot.add_cog(GarageCog(bot))
