"""
Imperiale RP — Cog /inventaire
Sac visuel avec items, besoins RP (faim, soif, santé), crafting, dons
"""
import discord
from discord import app_commands
from discord.ext import commands

import database as db
from config import (
    COLOR_MAIN, COLOR_SUCCESS, COLOR_ERROR,
    ITEMS_CATALOG, POIDS_MAX
)


# ─────────────────────────────────────────────────────────────────────────────
#  Helpers
# ─────────────────────────────────────────────────────────────────────────────
def barre(valeur: int, max_: int = 100, longueur: int = 10) -> str:
    rempli = round(valeur / max_ * longueur)
    return "█" * rempli + "░" * (longueur - rempli)


def categorie_emoji(cat: str) -> str:
    mapping = {
        "nourriture": "🍔",
        "medical": "🏥",
        "arme": "🔫",
        "drogue": "💊",
        "outil": "🔧",
        "finance": "💰",
    }
    return mapping.get(cat, "📦")


async def build_inventaire_embed(joueur_id: str, joueur_nom: str) -> discord.Embed:
    joueur = await db.get_joueur(joueur_id)
    items = await db.get_inventaire(joueur_id)
    poids = await db.poids_inventaire(joueur_id)

    embed = discord.Embed(
        title=f"🎒 Inventaire — {joueur_nom}",
        color=COLOR_MAIN
    )

    # ── Besoins RP ───────────────────────────────────────────────────────────
    faim = joueur["faim"]
    soif = joueur["soif"]
    sante = joueur["sante"]

    embed.add_field(
        name="❤️ Santé",
        value=f"`{barre(sante)}` {sante}/100",
        inline=True
    )
    embed.add_field(
        name="🍔 Faim",
        value=f"`{barre(faim)}` {faim}/100",
        inline=True
    )
    embed.add_field(
        name="💧 Soif",
        value=f"`{barre(soif)}` {soif}/100",
        inline=True
    )

    # ── Poids ────────────────────────────────────────────────────────────────
    poids_bar = barre(poids, POIDS_MAX, 10)
    embed.add_field(
        name=f"⚖️ Poids {poids}/{POIDS_MAX} kg",
        value=f"`{poids_bar}`",
        inline=False
    )

    # ── Objets ───────────────────────────────────────────────────────────────
    if not items:
        embed.add_field(name="📦 Sac vide", value="*Tu n'as rien dans ton inventaire.*", inline=False)
    else:
        # Grouper par catégorie
        cats: dict[str, list] = {}
        for row in items:
            info = ITEMS_CATALOG.get(row["item_id"])
            if not info:
                continue
            cat = info["cat"]
            if cat not in cats:
                cats[cat] = []
            cats[cat].append((info, row["quantite"]))

        for cat, liste in cats.items():
            lignes = " | ".join(
                f"{info['emoji']} {info['nom']} x{qty}"
                for info, qty in liste
            )
            embed.add_field(
                name=f"{categorie_emoji(cat)} {cat.capitalize()}",
                value=lignes,
                inline=False
            )

    embed.set_footer(text=f"💡 Utilise /utiliser pour consommer un objet")
    return embed


# ─────────────────────────────────────────────────────────────────────────────
#  Select Menu pour utiliser un item
# ─────────────────────────────────────────────────────────────────────────────
class UtiliserItemSelect(discord.ui.Select):
    def __init__(self, joueur_id: str, items):
        self.joueur_id = joueur_id
        options = []
        for row in items[:25]:
            info = ITEMS_CATALOG.get(row["item_id"])
            if not info:
                continue
            options.append(discord.SelectOption(
                label=f"{info['nom']} (x{row['quantite']})",
                value=row["item_id"],
                emoji=info["emoji"],
                description=f"Cat: {info['cat']} — Poids: {info['poids']}kg"
            ))
        if not options:
            options.append(discord.SelectOption(label="Aucun item disponible", value="none"))
        super().__init__(placeholder="Choisir un objet à utiliser...", options=options)

    async def callback(self, interaction: discord.Interaction):
        item_id = self.values[0]
        if item_id == "none":
            await interaction.response.send_message("❌ Ton inventaire est vide.", ephemeral=True)
            return
        info = ITEMS_CATALOG.get(item_id)
        if not info:
            await interaction.response.send_message("❌ Objet inconnu.", ephemeral=True)
            return

        joueur = await db.get_joueur(self.joueur_id)
        if not await db.retirer_item(self.joueur_id, item_id, 1):
            await interaction.response.send_message("❌ Tu n'as plus cet objet.", ephemeral=True)
            return

        # Effets
        updates = {}
        effets = []
        if "sante" in info:
            new_sante = min(100, joueur["sante"] + info["sante"])
            updates["sante"] = new_sante
            effets.append(f"❤️ Santé +{info['sante']} → {new_sante}/100")
        if "faim" in info:
            new_faim = min(100, joueur["faim"] + info["faim"])
            updates["faim"] = new_faim
            effets.append(f"🍔 Faim +{info['faim']} → {new_faim}/100")
        if "soif" in info:
            new_soif = min(100, joueur["soif"] + info["soif"])
            updates["soif"] = new_soif
            effets.append(f"💧 Soif +{info['soif']} → {new_soif}/100")

        if updates:
            await db.update_joueur(self.joueur_id, **updates)

        embed = discord.Embed(
            title=f"{info['emoji']} {info['nom']} utilisé",
            description="\n".join(effets) if effets else "*Aucun effet immédiat.*",
            color=COLOR_SUCCESS
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)


class InventaireView(discord.ui.View):
    def __init__(self, joueur_id: str, joueur_nom: str, items):
        super().__init__(timeout=120)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom
        if items:
            self.add_item(UtiliserItemSelect(joueur_id, items))

    @discord.ui.button(label="🎁 Donner un objet", style=discord.ButtonStyle.secondary, row=1)
    async def donner(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(DonnerItemModal(self.joueur_id))

    @discord.ui.button(label="🔄 Actualiser", style=discord.ButtonStyle.grey, row=1)
    async def actualiser(self, interaction: discord.Interaction, button: discord.ui.Button):
        items = await db.get_inventaire(self.joueur_id)
        embed = await build_inventaire_embed(self.joueur_id, self.joueur_nom)
        view = InventaireView(self.joueur_id, self.joueur_nom, items)
        await interaction.response.edit_message(embed=embed, view=view)


class DonnerItemModal(discord.ui.Modal, title="🎁 Donner un objet"):
    destinataire = discord.ui.TextInput(
        label="ID Discord du destinataire",
        placeholder="ex: 123456789012345678",
        max_length=20
    )
    item = discord.ui.TextInput(
        label="ID de l'objet",
        placeholder="ex: burger, bandage, pistolet...",
        max_length=30
    )
    quantite = discord.ui.TextInput(
        label="Quantité",
        placeholder="ex: 1",
        max_length=3,
        default="1"
    )

    def __init__(self, joueur_id):
        super().__init__()
        self.joueur_id = joueur_id

    async def on_submit(self, interaction: discord.Interaction):
        dest_id = self.destinataire.value.strip()
        item_id = self.item.value.strip().lower()
        try:
            qty = int(self.quantite.value)
            assert qty > 0
        except (ValueError, AssertionError):
            await interaction.response.send_message("❌ Quantité invalide.", ephemeral=True)
            return

        if item_id not in ITEMS_CATALOG:
            await interaction.response.send_message(
                f"❌ Objet `{item_id}` inconnu.\n"
                f"Items valides : {', '.join(ITEMS_CATALOG.keys())}",
                ephemeral=True
            )
            return

        dest = await db.get_joueur(dest_id)
        if not dest:
            await interaction.response.send_message("❌ Joueur introuvable.", ephemeral=True)
            return

        # Vérif poids destinataire
        poids_dest = await db.poids_inventaire(dest_id)
        info = ITEMS_CATALOG[item_id]
        if poids_dest + info["poids"] * qty > POIDS_MAX:
            await interaction.response.send_message("❌ Le destinataire n'a plus de place.", ephemeral=True)
            return

        if not await db.retirer_item(self.joueur_id, item_id, qty):
            await interaction.response.send_message("❌ Tu n'as pas assez de cet objet.", ephemeral=True)
            return

        await db.ajouter_item(dest_id, item_id, qty)
        await interaction.response.send_message(
            f"✅ Donné `{qty}x {info['emoji']} {info['nom']}` à `{dest['nom']}`.",
            ephemeral=True
        )


# ─────────────────────────────────────────────────────────────────────────────
#  COG
# ─────────────────────────────────────────────────────────────────────────────
class InventaireCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="inventaire", description="🎒 Ouvre ton sac et gère tes objets")
    async def inventaire(self, interaction: discord.Interaction):
        await db.get_or_create_joueur(str(interaction.user.id), interaction.user.display_name)
        items = await db.get_inventaire(str(interaction.user.id))
        embed = await build_inventaire_embed(str(interaction.user.id), interaction.user.display_name)
        view = InventaireView(str(interaction.user.id), interaction.user.display_name, items)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    @app_commands.command(name="donner_argent", description="💵 Donner du cash à un joueur")
    @app_commands.describe(joueur="@Joueur", montant="Montant cash")
    async def donner_argent(self, interaction: discord.Interaction, joueur: discord.Member, montant: int):
        if montant <= 0:
            await interaction.response.send_message("❌ Montant invalide.", ephemeral=True)
            return
        sender = await db.get_or_create_joueur(str(interaction.user.id), interaction.user.display_name)
        receiver = await db.get_or_create_joueur(str(joueur.id), joueur.display_name)
        if sender["argent_cash"] < montant:
            await interaction.response.send_message("❌ Cash insuffisant.", ephemeral=True)
            return
        await db.update_joueur(str(interaction.user.id), argent_cash=sender["argent_cash"] - montant)
        await db.update_joueur(str(joueur.id), argent_cash=receiver["argent_cash"] + montant)
        embed = discord.Embed(
            title="💵 Don effectué",
            description=f"{interaction.user.mention} → {joueur.mention}\n`${montant:,}`",
            color=COLOR_SUCCESS
        )
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="admin_item", description="[ADMIN] Donner un item à un joueur")
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.describe(joueur="@Joueur", item_id="ID de l'item", quantite="Quantité")
    async def admin_item(self, interaction: discord.Interaction, joueur: discord.Member, item_id: str, quantite: int = 1):
        if item_id not in ITEMS_CATALOG:
            await interaction.response.send_message(f"❌ Item `{item_id}` inconnu.", ephemeral=True)
            return
        await db.get_or_create_joueur(str(joueur.id), joueur.display_name)
        await db.ajouter_item(str(joueur.id), item_id, quantite)
        info = ITEMS_CATALOG[item_id]
        await interaction.response.send_message(
            f"✅ `{quantite}x {info['emoji']} {info['nom']}` ajouté à {joueur.mention}.",
            ephemeral=True
        )

    @app_commands.command(name="admin_argent", description="[ADMIN] Donner de l'argent à un joueur")
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.describe(joueur="@Joueur", montant="Montant", type_="cash ou banque")
    async def admin_argent(
        self, interaction: discord.Interaction,
        joueur: discord.Member, montant: int,
        type_: str = "cash"
    ):
        j = await db.get_or_create_joueur(str(joueur.id), joueur.display_name)
        if type_ == "banque":
            await db.update_joueur(str(joueur.id), argent_banque=j["argent_banque"] + montant)
        else:
            await db.update_joueur(str(joueur.id), argent_cash=j["argent_cash"] + montant)
        await interaction.response.send_message(
            f"✅ `${montant:,}` ({type_}) ajouté à {joueur.mention}.", ephemeral=True
        )


async def setup(bot):
    await bot.add_cog(InventaireCog(bot))
