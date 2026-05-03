"""
Imperiale RP — Cog /gang
Système de gangs/factions : création, membres, grades, caisse commune, territoire
"""
import discord
from discord import app_commands
from discord.ext import commands

import database as db
from config import COLOR_CRIME, COLOR_SUCCESS, COLOR_ERROR, COLOR_MAIN

GRADES_GANG = ["Recrue", "Membre", "Lieutenant", "Capitaine", "Boss"]

TERRITOIRES = [
    "Aucun", "Quartier Nord", "Quartier Sud", "Downtown", "Port Industrial",
    "Banlieue Est", "Banlieue Ouest", "Zone Industrielle", "Richmont Hills",
]

COULEURS_GANG = {
    "Rouge":   0xFF0000, "Bleu":    0x0000FF, "Vert":    0x00FF00,
    "Violet":  0x8B00FF, "Orange":  0xFF6600, "Jaune":   0xFFD700,
    "Blanc":   0xFFFFFF, "Noir":    0x1A1A1A, "Rose":    0xFF1493,
    "Cyan":    0x00FFFF,
}


def grade_emoji(grade: str) -> str:
    mapping = {
        "Recrue": "👤", "Membre": "🔫", "Lieutenant": "⭐",
        "Capitaine": "💎", "Boss": "👑"
    }
    return mapping.get(grade, "👤")


# ─────────────────────────────────────────────────────────────────────────────
#  PANEL GANG PRINCIPAL
# ─────────────────────────────────────────────────────────────────────────────
async def build_gang_embed(gang, membres) -> discord.Embed:
    embed = discord.Embed(
        title=f"[{gang['tag']}] {gang['nom']}",
        description=gang["description"] or "*Pas de description.*",
        color=gang["couleur"]
    )
    embed.add_field(name="👥 Membres", value=str(len(membres)), inline=True)
    embed.add_field(name="💰 Caisse", value=f"${gang['solde']:,}", inline=True)
    embed.add_field(name="🗺️ Territoire", value=gang["territoire"], inline=True)

    # Membres par grade
    boss = [m for m in membres if m["grade"] == "Boss"]
    caps = [m for m in membres if m["grade"] == "Capitaine"]
    lts = [m for m in membres if m["grade"] == "Lieutenant"]
    autres = [m for m in membres if m["grade"] in ("Membre", "Recrue")]

    if boss:
        embed.add_field(name="👑 Boss", value=", ".join(f"`{m['nom']}`" for m in boss), inline=False)
    if caps:
        embed.add_field(name="💎 Capitaines", value=", ".join(f"`{m['nom']}`" for m in caps), inline=False)
    if lts:
        embed.add_field(name="⭐ Lieutenants", value=", ".join(f"`{m['nom']}`" for m in lts[:5]), inline=False)
    if autres:
        embed.add_field(
            name=f"🔫 Membres / Recrues ({len(autres)})",
            value=", ".join(f"`{m['nom']}`" for m in autres[:8]) + ("..." if len(autres) > 8 else ""),
            inline=False
        )
    return embed


class GangView(discord.ui.View):
    def __init__(self, joueur_id: str, joueur_nom: str, gang, grade: str):
        super().__init__(timeout=120)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom
        self.gang = gang
        self.grade = grade
        is_boss = grade == "Boss"
        is_officier = grade in ("Boss", "Capitaine", "Lieutenant")

        # Boutons selon grade
        if not is_officier:
            self.remove_item(self.gerer_membres)
            self.remove_item(self.changer_territoire)

    @discord.ui.button(label="💰 Caisse commune", style=discord.ButtonStyle.primary, row=0)
    async def caisse(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(CaisseGangModal(self.joueur_id, self.gang["id"]))

    @discord.ui.button(label="📋 Membres", style=discord.ButtonStyle.secondary, row=0)
    async def voir_membres(self, interaction: discord.Interaction, button: discord.ui.Button):
        membres = await db.get_membres_gang(self.gang["id"])
        embed = discord.Embed(title=f"👥 Membres — [{self.gang['tag']}] {self.gang['nom']}", color=self.gang["couleur"])
        for m in membres:
            embed.add_field(
                name=f"{grade_emoji(m['grade'])} {m['nom']}",
                value=f"Grade: **{m['grade']}** | Depuis: {m['joined_at'][:10]}",
                inline=True
            )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(label="🚪 Quitter", style=discord.ButtonStyle.danger, row=0)
    async def quitter(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.grade == "Boss":
            await interaction.response.send_message(
                "❌ Le Boss ne peut pas quitter. Transfert de leadership ou dissolution requis.", ephemeral=True
            )
            return
        view = ConfirmQuitterView(self.joueur_id, self.joueur_nom, self.gang["id"])
        embed = discord.Embed(
            title="🚪 Quitter le gang",
            description=f"Confirmer pour quitter **[{self.gang['tag']}] {self.gang['nom']}** ?",
            color=COLOR_ERROR
        )
        await interaction.response.edit_message(embed=embed, view=view)

    @discord.ui.button(label="👥 Gérer membres", style=discord.ButtonStyle.success, row=1)
    async def gerer_membres(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(GererMembreModal(self.joueur_id, self.gang["id"], self.grade))

    @discord.ui.button(label="🗺️ Territoire", style=discord.ButtonStyle.secondary, row=1)
    async def changer_territoire(self, interaction: discord.Interaction, button: discord.ui.Button):
        view = TerritoireView(self.joueur_id, self.joueur_nom, self.gang)
        embed = discord.Embed(
            title="🗺️ Revendiquer un territoire",
            description="Sélectionne un territoire à contrôler pour ton gang.",
            color=COLOR_CRIME
        )
        await interaction.response.edit_message(embed=embed, view=view)

    @discord.ui.button(label="📝 Description", style=discord.ButtonStyle.grey, row=1)
    async def description(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.grade not in ("Boss", "Capitaine"):
            await interaction.response.send_message("❌ Seul le Boss/Capitaine peut modifier.", ephemeral=True)
            return
        await interaction.response.send_modal(DescriptionGangModal(self.gang["id"]))


class CaisseGangModal(discord.ui.Modal, title="💰 Caisse commune du Gang"):
    action = discord.ui.TextInput(label="Action (deposer / retirer)", max_length=10, default="deposer")
    montant = discord.ui.TextInput(label="Montant ($)", max_length=10)

    def __init__(self, joueur_id, gang_id):
        super().__init__()
        self.joueur_id = joueur_id
        self.gang_id = gang_id

    async def on_submit(self, interaction: discord.Interaction):
        action = self.action.value.lower().strip()
        try:
            montant = int(self.montant.value)
            assert montant > 0
        except (ValueError, AssertionError):
            await interaction.response.send_message("❌ Montant invalide.", ephemeral=True)
            return

        joueur = await db.get_joueur(self.joueur_id)
        gang = await db.get_gang(self.gang_id)

        if action == "deposer":
            if joueur["argent_cash"] < montant:
                await interaction.response.send_message("❌ Cash insuffisant.", ephemeral=True)
                return
            await db.update_joueur(self.joueur_id, argent_cash=joueur["argent_cash"] - montant)
            await db.update_gang(self.gang_id, solde=gang["solde"] + montant)
            await db.ajouter_transaction(self.joueur_id, "depense", montant, f"Dépôt caisse gang [{gang['tag']}]")
            await interaction.response.send_message(f"✅ `${montant:,}` versé à la caisse du gang.", ephemeral=True)

        elif action == "retirer":
            # Seul Boss/Capitaine peut retirer
            membre_info = await db.get_gang_du_joueur(self.joueur_id)
            if not membre_info or membre_info["grade"] not in ("Boss", "Capitaine"):
                await interaction.response.send_message("❌ Seul le Boss ou Capitaine peut retirer.", ephemeral=True)
                return
            if gang["solde"] < montant:
                await interaction.response.send_message("❌ Caisse insuffisante.", ephemeral=True)
                return
            await db.update_gang(self.gang_id, solde=gang["solde"] - montant)
            await db.update_joueur(self.joueur_id, argent_cash=joueur["argent_cash"] + montant)
            await db.ajouter_transaction(self.joueur_id, "gain", montant, f"Retrait caisse gang [{gang['tag']}]")
            await interaction.response.send_message(f"✅ `${montant:,}` retiré de la caisse.", ephemeral=True)
        else:
            await interaction.response.send_message("❌ Action invalide (deposer / retirer).", ephemeral=True)


class GererMembreModal(discord.ui.Modal, title="👥 Gérer un membre"):
    cible_id = discord.ui.TextInput(label="ID Discord du membre", max_length=20)
    action = discord.ui.TextInput(
        label="Action (promouvoir / rétrograder / expulser / inviter)",
        max_length=15
    )

    def __init__(self, officier_id, gang_id, grade_officier):
        super().__init__()
        self.officier_id = officier_id
        self.gang_id = gang_id
        self.grade_officier = grade_officier

    async def on_submit(self, interaction: discord.Interaction):
        cible_id = self.cible_id.value.strip()
        action = self.action.value.lower().strip()

        cible = await db.get_joueur(cible_id)
        if not cible:
            await interaction.response.send_message("❌ Joueur introuvable.", ephemeral=True)
            return

        if action == "expulser":
            await db.quitter_gang(self.gang_id, cible_id)
            await interaction.response.send_message(f"✅ `{cible['nom']}` expulsé du gang.", ephemeral=True)

        elif action == "inviter":
            gang_cible = await db.get_gang_du_joueur(cible_id)
            if gang_cible:
                await interaction.response.send_message("❌ Ce joueur est déjà dans un gang.", ephemeral=True)
                return
            await db.rejoindre_gang(self.gang_id, cible_id, "Recrue")
            await interaction.response.send_message(f"✅ `{cible['nom']}` invité comme Recrue.", ephemeral=True)

        elif action in ("promouvoir", "rétrograder"):
            membres = await db.get_membres_gang(self.gang_id)
            membre = next((m for m in membres if m["joueur_id"] == cible_id), None)
            if not membre:
                await interaction.response.send_message("❌ Ce joueur n'est pas dans le gang.", ephemeral=True)
                return
            idx = GRADES_GANG.index(membre["grade"])
            if action == "promouvoir":
                if idx >= len(GRADES_GANG) - 2:  # Ne peut pas promouvoir au rang Boss
                    await interaction.response.send_message("❌ Grade maximum atteint (ou Boss uniquement via transfert).", ephemeral=True)
                    return
                new_grade = GRADES_GANG[idx + 1]
            else:
                if idx <= 0:
                    await interaction.response.send_message("❌ Grade minimum déjà atteint.", ephemeral=True)
                    return
                new_grade = GRADES_GANG[idx - 1]
            await db.update_grade_membre(self.gang_id, cible_id, new_grade)
            await interaction.response.send_message(
                f"✅ `{cible['nom']}` est maintenant **{new_grade}**.", ephemeral=True
            )
        else:
            await interaction.response.send_message("❌ Action invalide.", ephemeral=True)


class TerritoireView(discord.ui.View):
    def __init__(self, joueur_id, joueur_nom, gang):
        super().__init__(timeout=60)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom
        self.gang = gang
        options = [
            discord.SelectOption(label=t, value=t)
            for t in TERRITOIRES
        ]
        select = discord.ui.Select(placeholder="Choisir un territoire...", options=options)
        select.callback = self._territoire_callback
        self.add_item(select)

    async def _territoire_callback(self, interaction: discord.Interaction):
        territoire = interaction.data["values"][0]
        await db.update_gang(self.gang["id"], territoire=territoire)
        embed = discord.Embed(
            title="🗺️ Territoire revendiqué",
            description=f"**[{self.gang['tag']}] {self.gang['nom']}** contrôle maintenant : **{territoire}**",
            color=COLOR_CRIME
        )
        await interaction.response.edit_message(embed=embed, view=discord.ui.View())


class DescriptionGangModal(discord.ui.Modal, title="📝 Description du gang"):
    desc = discord.ui.TextInput(
        label="Description",
        style=discord.TextStyle.paragraph,
        max_length=200,
        placeholder="Décris ton gang..."
    )

    def __init__(self, gang_id):
        super().__init__()
        self.gang_id = gang_id

    async def on_submit(self, interaction: discord.Interaction):
        await db.update_gang(self.gang_id, description=self.desc.value)
        await interaction.response.send_message("✅ Description mise à jour.", ephemeral=True)


class ConfirmQuitterView(discord.ui.View):
    def __init__(self, joueur_id, joueur_nom, gang_id):
        super().__init__(timeout=30)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom
        self.gang_id = gang_id

    @discord.ui.button(label="✅ Quitter", style=discord.ButtonStyle.danger)
    async def confirmer(self, interaction: discord.Interaction, button: discord.ui.Button):
        await db.quitter_gang(self.gang_id, self.joueur_id)
        embed = discord.Embed(
            title="🚪 Tu as quitté le gang.",
            description="Tu es maintenant sans affiliation.",
            color=COLOR_SUCCESS
        )
        await interaction.response.edit_message(embed=embed, view=discord.ui.View())

    @discord.ui.button(label="❌ Annuler", style=discord.ButtonStyle.grey)
    async def annuler(self, interaction: discord.Interaction, button: discord.ui.Button):
        gang = await db.get_gang(self.gang_id)
        membres = await db.get_membres_gang(self.gang_id)
        gang_info = await db.get_gang_du_joueur(self.joueur_id)
        view = GangView(self.joueur_id, self.joueur_nom, gang, gang_info["grade"])
        embed = await build_gang_embed(gang, membres)
        await interaction.response.edit_message(embed=embed, view=view)


# ─────────────────────────────────────────────────────────────────────────────
#  CRÉER UN GANG
# ─────────────────────────────────────────────────────────────────────────────
class CreerGangModal(discord.ui.Modal, title="👥 Créer un Gang"):
    nom = discord.ui.TextInput(label="Nom du gang", min_length=3, max_length=30)
    tag = discord.ui.TextInput(label="Tag (3 lettres max)", min_length=2, max_length=4, placeholder="ex: IMP")
    couleur_nom = discord.ui.TextInput(
        label="Couleur (Rouge, Bleu, Vert, Violet...)",
        max_length=15, default="Rouge"
    )
    description = discord.ui.TextInput(
        label="Description courte",
        style=discord.TextStyle.paragraph,
        max_length=150,
        required=False
    )

    def __init__(self, joueur_id, joueur_nom):
        super().__init__()
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom

    async def on_submit(self, interaction: discord.Interaction):
        # Vérif déjà dans un gang
        gang_actuel = await db.get_gang_du_joueur(self.joueur_id)
        if gang_actuel:
            await interaction.response.send_message("❌ Tu es déjà dans un gang. Quitte-le d'abord.", ephemeral=True)
            return

        nom = self.nom.value.strip()
        tag = self.tag.value.strip().upper()

        # Vérif unicité
        existing = await db.get_gang_by_nom(nom)
        if existing:
            await interaction.response.send_message("❌ Ce nom de gang est déjà pris.", ephemeral=True)
            return

        couleur = COULEURS_GANG.get(self.couleur_nom.value.strip().capitalize(), 0xFF0000)

        # Coût de création
        cout = 10000
        joueur = await db.get_joueur(self.joueur_id)
        if joueur["argent_cash"] < cout:
            await interaction.response.send_message(f"❌ Il faut `${cout:,}` pour créer un gang.", ephemeral=True)
            return
        await db.update_joueur(self.joueur_id, argent_cash=joueur["argent_cash"] - cout)

        gang = await db.creer_gang(nom, tag, self.joueur_id, couleur)
        if self.description.value:
            await db.update_gang(gang["id"], description=self.description.value)

        embed = discord.Embed(
            title=f"🎉 Gang créé : [{tag}] {nom}",
            description="Tu en es le **Boss**. Recrute tes membres avec `/gang inviter`.",
            color=couleur
        )
        embed.add_field(name="💰 Coût création", value=f"`${cout:,}`", inline=True)
        await interaction.response.send_message(embed=embed, ephemeral=True)


# ─────────────────────────────────────────────────────────────────────────────
#  COG
# ─────────────────────────────────────────────────────────────────────────────
class GangCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="gang", description="👥 Panel de ton gang")
    async def gang(self, interaction: discord.Interaction):
        await db.get_or_create_joueur(str(interaction.user.id), interaction.user.display_name)
        gang_info = await db.get_gang_du_joueur(str(interaction.user.id))

        if not gang_info:
            embed = discord.Embed(
                title="👥 Tu n'as pas de gang",
                description=(
                    "Crée ton propre gang ou rejoins-en un.\n\n"
                    "💰 Création : `$10,000`\n"
                    "Pour rejoindre, demande à un officier de t'inviter."
                ),
                color=COLOR_CRIME
            )
            view = SansGangView(str(interaction.user.id), interaction.user.display_name)
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
            return

        gang = await db.get_gang(gang_info["id"])
        membres = await db.get_membres_gang(gang_info["id"])
        embed = await build_gang_embed(gang, membres)
        view = GangView(str(interaction.user.id), interaction.user.display_name, gang, gang_info["grade"])
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    @app_commands.command(name="gangs", description="🏆 Classement des gangs")
    async def gangs(self, interaction: discord.Interaction):
        tous = await db.get_tous_gangs()
        embed = discord.Embed(title="🏆 Classement des Gangs", color=COLOR_CRIME)
        if not tous:
            embed.description = "*Aucun gang actif.*"
        else:
            for i, g in enumerate(tous[:10], 1):
                medal = ["🥇", "🥈", "🥉"][i-1] if i <= 3 else f"#{i}"
                embed.add_field(
                    name=f"{medal} [{g['tag']}] {g['nom']}",
                    value=f"👥 {g['nb_membres']} membres | 💰 ${g['solde']:,} | 🗺️ {g['territoire']}",
                    inline=False
                )
        await interaction.response.send_message(embed=embed)


class SansGangView(discord.ui.View):
    def __init__(self, joueur_id, joueur_nom):
        super().__init__(timeout=60)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom

    @discord.ui.button(label="👑 Créer un gang", style=discord.ButtonStyle.danger)
    async def creer(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(CreerGangModal(self.joueur_id, self.joueur_nom))

    @discord.ui.button(label="🏆 Voir les gangs", style=discord.ButtonStyle.secondary)
    async def voir_gangs(self, interaction: discord.Interaction, button: discord.ui.Button):
        tous = await db.get_tous_gangs()
        embed = discord.Embed(title="🏆 Classement des Gangs", color=COLOR_CRIME)
        for i, g in enumerate(tous[:10], 1):
            embed.add_field(
                name=f"#{i} [{g['tag']}] {g['nom']}",
                value=f"👥 {g['nb_membres']} | 💰 ${g['solde']:,} | 🗺️ {g['territoire']}",
                inline=False
            )
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot):
    await bot.add_cog(GangCog(bot))
