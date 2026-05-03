"""
Imperiale RP — Cog /maison
Système immobilier : achat, coffre maison, loyer, amélioration de niveau
"""
import discord
from discord import app_commands
from discord.ext import commands
import json

import database as db
from config import COLOR_MAIN, COLOR_SUCCESS, COLOR_ERROR, COLOR_GOLD, ITEMS_CATALOG

# ── Catalogue de maisons ──────────────────────────────────────────────────────
MAISONS_CATALOGUE = [
    {"adresse": "12 Rue des Mimosas",       "quartier": "Banlieue Sud",   "prix": 50000,  "loyer": 500,  "coffre_max": 30,  "emoji": "🏠"},
    {"adresse": "7 Avenue du Soleil",        "quartier": "Centre-Ville",   "prix": 120000, "loyer": 1200, "coffre_max": 50,  "emoji": "🏡"},
    {"adresse": "Appartement 4B Tower",      "quartier": "Downtown",       "prix": 200000, "loyer": 2000, "coffre_max": 80,  "emoji": "🏢"},
    {"adresse": "Villa des Hauteurs",        "quartier": "Richmont Hills", "prix": 500000, "loyer": 5000, "coffre_max": 150, "emoji": "🏰"},
    {"adresse": "Penthouse Sky Palace",      "quartier": "Richmont Hills", "prix": 1000000,"loyer": 10000,"coffre_max": 200, "emoji": "🌆"},
]

# ── Améliorations de niveau ───────────────────────────────────────────────────
AMELIORATIONS = {
    2: {"nom": "Sécurité renforcée",     "cout": 30000,  "bonus_coffre": 20, "description": "Alarme, serrures renforcées"},
    3: {"nom": "Agrandissement",         "cout": 80000,  "bonus_coffre": 50, "description": "Pièce supplémentaire"},
    4: {"nom": "Safe-room",              "cout": 150000, "bonus_coffre": 100,"description": "Coffre blindé intégré"},
    5: {"nom": "Bunker souterrain",      "cout": 400000, "bonus_coffre": 200,"description": "Stockage ultra-sécurisé"},
}


def poids_coffre_maison(coffre: dict) -> float:
    total = 0.0
    for item_id, qty in coffre.items():
        info = ITEMS_CATALOG.get(item_id)
        if info:
            total += info["poids"] * qty
    return round(total, 2)


def coffre_max_avec_niveau(niveau: int, coffre_base: int) -> int:
    bonus = sum(a["bonus_coffre"] for lvl, a in AMELIORATIONS.items() if lvl <= niveau)
    return coffre_base + bonus


# ─────────────────────────────────────────────────────────────────────────────
#  VUE PRINCIPALE MAISON
# ─────────────────────────────────────────────────────────────────────────────
class MaisonView(discord.ui.View):
    def __init__(self, joueur_id: str, joueur_nom: str, maison=None):
        super().__init__(timeout=120)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom
        self.maison = maison

    def _embed(self):
        if not self.maison:
            embed = discord.Embed(
                title="🏠 Immobilier — Tu n'as pas de bien",
                description="Achète une propriété pour stocker tes objets et payer moins de loyer.",
                color=COLOR_MAIN
            )
            return embed

        # Trouver infos catalogue
        cat = next((m for m in MAISONS_CATALOGUE if m["adresse"] == self.maison["adresse"]), None)
        coffre = json.loads(self.maison["coffre"] or "{}")
        poids = poids_coffre_maison(coffre)
        coffre_base = cat["coffre_max"] if cat else 30
        coffre_max = coffre_max_avec_niveau(self.maison["niveau"], coffre_base)
        nb_items = sum(coffre.values())

        embed = discord.Embed(
            title=f"{cat['emoji'] if cat else '🏠'} {self.maison['adresse']}",
            description=f"📍 **Quartier :** {cat['quartier'] if cat else '?'}",
            color=COLOR_GOLD
        )
        embed.add_field(name="⭐ Niveau", value=f"{self.maison['niveau']}/5", inline=True)
        embed.add_field(name="💰 Valeur", value=f"${self.maison['valeur']:,}", inline=True)
        embed.add_field(name="🏧 Loyer", value=f"${self.maison['loyer']:,}/j", inline=True)
        embed.add_field(
            name=f"📦 Coffre ({poids}/{coffre_max} kg — {nb_items} objets)",
            value="\n".join(
                f"{ITEMS_CATALOG.get(k, {}).get('emoji','📦')} {ITEMS_CATALOG.get(k, {}).get('nom', k)} x{qty}"
                for k, qty in coffre.items()
            ) or "*Vide*",
            inline=False
        )
        if self.maison["niveau"] < 5:
            next_lvl = self.maison["niveau"] + 1
            amelio = AMELIORATIONS.get(next_lvl)
            if amelio:
                embed.add_field(
                    name=f"🔨 Amélioration niveau {next_lvl}",
                    value=f"**{amelio['nom']}** — `${amelio['cout']:,}`\n{amelio['description']}",
                    inline=False
                )
        return embed

    @discord.ui.button(label="🏪 Acheter propriété", style=discord.ButtonStyle.primary, row=0)
    async def acheter(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.maison:
            await interaction.response.send_message("❌ Tu possèdes déjà une propriété. Vends-la d'abord.", ephemeral=True)
            return
        embed = build_marche_immo_embed()
        view = MarcheImmoView(self.joueur_id, self.joueur_nom)
        await interaction.response.edit_message(embed=embed, view=view)

    @discord.ui.button(label="📦 Coffre", style=discord.ButtonStyle.secondary, row=0)
    async def coffre(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not self.maison:
            await interaction.response.send_message("❌ Tu n'as pas de maison.", ephemeral=True)
            return
        await interaction.response.send_modal(CoffreMaisonModal(self.joueur_id))

    @discord.ui.button(label="🔨 Améliorer", style=discord.ButtonStyle.success, row=0)
    async def ameliorer(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not self.maison:
            await interaction.response.send_message("❌ Tu n'as pas de maison.", ephemeral=True)
            return
        if self.maison["niveau"] >= 5:
            await interaction.response.send_message("✅ Ta propriété est au niveau maximum !", ephemeral=True)
            return
        next_lvl = self.maison["niveau"] + 1
        amelio = AMELIORATIONS[next_lvl]
        view = ConfirmAmelioView(self.joueur_id, self.joueur_nom, next_lvl, amelio)
        embed = discord.Embed(
            title=f"🔨 Améliorer au niveau {next_lvl}",
            description=(
                f"**{amelio['nom']}**\n{amelio['description']}\n\n"
                f"Coût : `${amelio['cout']:,}`"
            ),
            color=COLOR_GOLD
        )
        await interaction.response.edit_message(embed=embed, view=view)

    @discord.ui.button(label="💸 Vendre maison", style=discord.ButtonStyle.danger, row=1)
    async def vendre(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not self.maison:
            await interaction.response.send_message("❌ Tu n'as pas de maison.", ephemeral=True)
            return
        revente = int(self.maison["valeur"] * 0.75)
        view = ConfirmVenteMaisonView(self.joueur_id, self.joueur_nom, revente)
        embed = discord.Embed(
            title="💸 Vendre ta propriété",
            description=f"Prix de revente : **${revente:,}** (75% de la valeur)\nLe coffre sera vidé.",
            color=COLOR_ERROR
        )
        await interaction.response.edit_message(embed=embed, view=view)

    @discord.ui.button(label="🔄 Actualiser", style=discord.ButtonStyle.grey, row=1)
    async def actualiser(self, interaction: discord.Interaction, button: discord.ui.Button):
        maison = await db.get_maison(self.joueur_id)
        view = MaisonView(self.joueur_id, self.joueur_nom, maison)
        await interaction.response.edit_message(embed=view._embed(), view=view)


# ─────────────────────────────────────────────────────────────────────────────
#  COFFRE MAISON
# ─────────────────────────────────────────────────────────────────────────────
class CoffreMaisonModal(discord.ui.Modal, title="📦 Coffre de la maison"):
    action = discord.ui.TextInput(label="Action (deposer / retirer)", max_length=10, default="deposer")
    item_id = discord.ui.TextInput(label="Item ID (ex: bandage, pistolet)", max_length=30)
    quantite = discord.ui.TextInput(label="Quantité", max_length=3, default="1")

    def __init__(self, joueur_id):
        super().__init__()
        self.joueur_id = joueur_id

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

        maison = await db.get_maison(self.joueur_id)
        if not maison:
            await interaction.response.send_message("❌ Tu n'as pas de maison.", ephemeral=True)
            return

        coffre = await db.get_coffre_maison(self.joueur_id)
        info_item = ITEMS_CATALOG[item_id]
        cat = next((m for m in MAISONS_CATALOGUE if m["adresse"] == maison["adresse"]), None)
        coffre_base = cat["coffre_max"] if cat else 30
        coffre_max = coffre_max_avec_niveau(maison["niveau"], coffre_base)
        poids_actuel = poids_coffre_maison(coffre)

        if action == "deposer":
            if poids_actuel + info_item["poids"] * qty > coffre_max:
                await interaction.response.send_message(f"❌ Coffre plein ! ({poids_actuel}/{coffre_max} kg)", ephemeral=True)
                return
            if not await db.retirer_item(self.joueur_id, item_id, qty):
                await interaction.response.send_message("❌ Tu n'as pas assez de cet item.", ephemeral=True)
                return
            coffre[item_id] = coffre.get(item_id, 0) + qty
            await db.set_coffre_maison(self.joueur_id, coffre)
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
            await db.set_coffre_maison(self.joueur_id, coffre)
            await db.ajouter_item(self.joueur_id, item_id, qty)
            await interaction.response.send_message(
                f"✅ `{qty}x {info_item['emoji']} {info_item['nom']}` récupéré du coffre.", ephemeral=True
            )
        else:
            await interaction.response.send_message("❌ Action invalide.", ephemeral=True)


# ─────────────────────────────────────────────────────────────────────────────
#  MARCHÉ IMMOBILIER
# ─────────────────────────────────────────────────────────────────────────────
def build_marche_immo_embed() -> discord.Embed:
    embed = discord.Embed(title="🏘️ Marché Immobilier — Imperiale", color=COLOR_GOLD)
    for i, m in enumerate(MAISONS_CATALOGUE, 1):
        embed.add_field(
            name=f"{m['emoji']} {m['adresse']} — {m['quartier']}",
            value=f"💰 `${m['prix']:,}` | 🏧 Loyer `${m['loyer']:,}/j` | 📦 Coffre `{m['coffre_max']}kg`",
            inline=False
        )
    return embed


class MarcheImmoView(discord.ui.View):
    def __init__(self, joueur_id, joueur_nom):
        super().__init__(timeout=120)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom
        options = [
            discord.SelectOption(
                label=f"{m['adresse']} — ${m['prix']:,}",
                value=str(i),
                emoji=m["emoji"],
                description=f"{m['quartier']} | Coffre {m['coffre_max']}kg | Loyer ${m['loyer']:,}/j"
            )
            for i, m in enumerate(MAISONS_CATALOGUE)
        ]
        select = discord.ui.Select(placeholder="Choisir une propriété...", options=options)
        select.callback = self._acheter_callback
        self.add_item(select)

    async def _acheter_callback(self, interaction: discord.Interaction):
        idx = int(interaction.data["values"][0])
        bien = MAISONS_CATALOGUE[idx]
        joueur = await db.get_joueur(self.joueur_id)
        total = joueur["argent_cash"] + joueur["argent_banque"]
        if total < bien["prix"]:
            await interaction.response.send_message(
                f"❌ Fonds insuffisants. Il te faut `${bien['prix']:,}`.", ephemeral=True
            )
            return

        view = ConfirmAchatMaisonView(self.joueur_id, self.joueur_nom, bien)
        embed = discord.Embed(
            title=f"{bien['emoji']} Confirmer l'achat",
            description=f"**{bien['adresse']}** — {bien['quartier']}\nPrix : `${bien['prix']:,}` | Loyer : `${bien['loyer']:,}/jour`",
            color=COLOR_GOLD
        )
        await interaction.response.edit_message(embed=embed, view=view)

    @discord.ui.button(label="↩️ Retour", style=discord.ButtonStyle.grey, row=1)
    async def retour(self, interaction: discord.Interaction, button: discord.ui.Button):
        maison = await db.get_maison(self.joueur_id)
        view = MaisonView(self.joueur_id, self.joueur_nom, maison)
        await interaction.response.edit_message(embed=view._embed(), view=view)


class ConfirmAchatMaisonView(discord.ui.View):
    def __init__(self, joueur_id, joueur_nom, bien):
        super().__init__(timeout=30)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom
        self.bien = bien

    @discord.ui.button(label="✅ Acheter", style=discord.ButtonStyle.success)
    async def confirmer(self, interaction: discord.Interaction, button: discord.ui.Button):
        joueur = await db.get_joueur(self.joueur_id)
        prix = self.bien["prix"]
        cash = joueur["argent_cash"]
        banque = joueur["argent_banque"]
        if cash >= prix:
            await db.update_joueur(self.joueur_id, argent_cash=cash - prix)
        else:
            reste = prix - cash
            await db.update_joueur(self.joueur_id, argent_cash=0, argent_banque=banque - reste)

        await db.acheter_maison(self.joueur_id, self.bien["adresse"], prix, self.bien["loyer"])
        await db.ajouter_transaction(self.joueur_id, "depense", prix, f"Achat {self.bien['adresse']}")

        embed = discord.Embed(
            title="🎉 Propriété achetée !",
            description=f"{self.bien['emoji']} **{self.bien['adresse']}** t'appartient désormais.",
            color=COLOR_SUCCESS
        )
        embed.add_field(name="💡 Astuce", value="Améliore ta maison pour agrandir le coffre !", inline=False)
        maison = await db.get_maison(self.joueur_id)
        view = MaisonView(self.joueur_id, self.joueur_nom, maison)
        await interaction.response.edit_message(embed=view._embed(), view=view)

    @discord.ui.button(label="❌ Annuler", style=discord.ButtonStyle.grey)
    async def annuler(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = build_marche_immo_embed()
        view = MarcheImmoView(self.joueur_id, self.joueur_nom)
        await interaction.response.edit_message(embed=embed, view=view)


class ConfirmAmelioView(discord.ui.View):
    def __init__(self, joueur_id, joueur_nom, niveau, amelio):
        super().__init__(timeout=30)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom
        self.niveau = niveau
        self.amelio = amelio

    @discord.ui.button(label="🔨 Confirmer", style=discord.ButtonStyle.success)
    async def confirmer(self, interaction: discord.Interaction, button: discord.ui.Button):
        joueur = await db.get_joueur(self.joueur_id)
        cout = self.amelio["cout"]
        total = joueur["argent_cash"] + joueur["argent_banque"]
        if total < cout:
            await interaction.response.send_message(f"❌ Fonds insuffisants (`${cout:,}` requis).", ephemeral=True)
            return
        if joueur["argent_cash"] >= cout:
            await db.update_joueur(self.joueur_id, argent_cash=joueur["argent_cash"] - cout)
        else:
            reste = cout - joueur["argent_cash"]
            await db.update_joueur(self.joueur_id, argent_cash=0, argent_banque=joueur["argent_banque"] - reste)
        await db.update_maison(self.joueur_id, niveau=self.niveau)
        await db.ajouter_transaction(self.joueur_id, "depense", cout, f"Amélioration maison niv.{self.niveau}")
        maison = await db.get_maison(self.joueur_id)
        view = MaisonView(self.joueur_id, self.joueur_nom, maison)
        embed = discord.Embed(
            title=f"✅ Maison améliorée — Niveau {self.niveau} !",
            description=f"**{self.amelio['nom']}** installé.",
            color=COLOR_SUCCESS
        )
        await interaction.response.edit_message(embed=embed, view=view)

    @discord.ui.button(label="❌ Annuler", style=discord.ButtonStyle.grey)
    async def annuler(self, interaction: discord.Interaction, button: discord.ui.Button):
        maison = await db.get_maison(self.joueur_id)
        view = MaisonView(self.joueur_id, self.joueur_nom, maison)
        await interaction.response.edit_message(embed=view._embed(), view=view)


class ConfirmVenteMaisonView(discord.ui.View):
    def __init__(self, joueur_id, joueur_nom, revente):
        super().__init__(timeout=30)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom
        self.revente = revente

    @discord.ui.button(label="✅ Vendre", style=discord.ButtonStyle.danger)
    async def confirmer(self, interaction: discord.Interaction, button: discord.ui.Button):
        joueur = await db.get_joueur(self.joueur_id)
        await db.update_joueur(self.joueur_id, argent_cash=joueur["argent_cash"] + self.revente)
        await db.ajouter_transaction(self.joueur_id, "gain", self.revente, "Vente propriété")
        # Supprimer la maison
        import aiosqlite
        from config import DATABASE_PATH
        async with aiosqlite.connect(DATABASE_PATH) as dbase:
            await dbase.execute("DELETE FROM maisons WHERE owner_id = ?", (self.joueur_id,))
            await dbase.commit()
        embed = discord.Embed(
            title="✅ Propriété vendue",
            description=f"Tu as reçu `${self.revente:,}` en cash.",
            color=COLOR_SUCCESS
        )
        view = MaisonView(self.joueur_id, self.joueur_nom, None)
        await interaction.response.edit_message(embed=view._embed(), view=view)

    @discord.ui.button(label="❌ Annuler", style=discord.ButtonStyle.grey)
    async def annuler(self, interaction: discord.Interaction, button: discord.ui.Button):
        maison = await db.get_maison(self.joueur_id)
        view = MaisonView(self.joueur_id, self.joueur_nom, maison)
        await interaction.response.edit_message(embed=view._embed(), view=view)


# ─────────────────────────────────────────────────────────────────────────────
#  COG
# ─────────────────────────────────────────────────────────────────────────────
class MaisonCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="maison", description="🏠 Gérer ta propriété")
    async def maison(self, interaction: discord.Interaction):
        await db.get_or_create_joueur(str(interaction.user.id), interaction.user.display_name)
        maison = await db.get_maison(str(interaction.user.id))
        view = MaisonView(str(interaction.user.id), interaction.user.display_name, maison)
        await interaction.response.send_message(embed=view._embed(), view=view, ephemeral=True)

    @app_commands.command(name="marche_immo", description="🏘️ Voir les propriétés disponibles")
    async def marche_immo(self, interaction: discord.Interaction):
        embed = build_marche_immo_embed()
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="loyer", description="🏧 Payer ton loyer journalier")
    async def loyer(self, interaction: discord.Interaction):
        maison = await db.get_maison(str(interaction.user.id))
        if not maison or maison["loyer"] == 0:
            await interaction.response.send_message("❌ Tu n'as pas de bien à payer.", ephemeral=True)
            return
        joueur = await db.get_joueur(str(interaction.user.id))
        loyer = maison["loyer"]
        if joueur["argent_banque"] < loyer:
            await interaction.response.send_message(f"❌ Fonds bancaires insuffisants pour le loyer (`${loyer:,}`).", ephemeral=True)
            return
        await db.update_joueur(str(interaction.user.id), argent_banque=joueur["argent_banque"] - loyer)
        await db.ajouter_transaction(str(interaction.user.id), "depense", loyer, f"Loyer {maison['adresse']}")
        await interaction.response.send_message(
            f"🏧 Loyer de `${loyer:,}` payé pour **{maison['adresse']}**.", ephemeral=True
        )


async def setup(bot):
    await bot.add_cog(MaisonCog(bot))
