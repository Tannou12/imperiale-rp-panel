"""
Imperiale RP — Cog /profil & /missions
Carte de profil complète + missions journalières avec objectifs et récompenses
"""
import discord
from discord import app_commands
from discord.ext import commands
import random

import database as db
from config import (
    COLOR_MAIN, COLOR_SUCCESS, COLOR_ERROR, COLOR_GOLD,
    METIERS, GRADES_POLICE
)

# ─────────────────────────────────────────────────────────────────────────────
#  Pool de missions journalières
# ─────────────────────────────────────────────────────────────────────────────
POOL_MISSIONS = [
    {"type": "argent",    "description": "Accumuler $5,000 en cash",                    "objectif": 5000,  "recompense": 500},
    {"type": "argent",    "description": "Faire un virement de $2,000",                 "objectif": 2000,  "recompense": 300},
    {"type": "salaire",   "description": "Percevoir ton salaire 3 fois",                "objectif": 3,     "recompense": 1500},
    {"type": "braquage",  "description": "Réussir 1 braquage",                          "objectif": 1,     "recompense": 3000},
    {"type": "braquage",  "description": "Réussir 2 braquages",                         "objectif": 2,     "recompense": 6000},
    {"type": "drogue",    "description": "Produire 3 doses de drogue",                  "objectif": 3,     "recompense": 2000},
    {"type": "drogue",    "description": "Vendre de la drogue pour $1,000",             "objectif": 1000,  "recompense": 2500},
    {"type": "sms",       "description": "Envoyer 5 SMS",                               "objectif": 5,     "recompense": 200},
    {"type": "instagram", "description": "Poster 2 photos sur Instagram RP",            "objectif": 2,     "recompense": 300},
    {"type": "vol",       "description": "Réussir 3 vols à la tire",                    "objectif": 3,     "recompense": 1200},
    {"type": "soins",     "description": "Soigner 2 joueurs (SAMU uniquement)",         "objectif": 2,     "recompense": 800},
    {"type": "dossier",   "description": "Créer 3 dossiers MDT (Police uniquement)",    "objectif": 3,     "recompense": 1000},
    {"type": "vehicule",  "description": "Faire le plein de ton véhicule 2 fois",       "objectif": 2,     "recompense": 400},
    {"type": "depot",     "description": "Déposer $3,000 en banque",                    "objectif": 3000,  "recompense": 600},
    {"type": "gang",      "description": "Déposer $1,000 dans la caisse du gang",       "objectif": 1000,  "recompense": 1500},
]

NB_MISSIONS_PAR_JOUR = 4


def barre(valeur: int, max_: int = 100, longueur: int = 12) -> str:
    rempli = round(min(valeur, max_) / max_ * longueur)
    return "█" * rempli + "░" * (longueur - rempli)


def etoiles_richesse(total: int) -> str:
    if total < 5000:      return "⭐"
    elif total < 20000:   return "⭐⭐"
    elif total < 100000:  return "⭐⭐⭐"
    elif total < 500000:  return "⭐⭐⭐⭐"
    else:                 return "⭐⭐⭐⭐⭐"


# ─────────────────────────────────────────────────────────────────────────────
#  PROFIL
# ─────────────────────────────────────────────────────────────────────────────
async def build_profil_embed(joueur, discord_user: discord.Member) -> discord.Embed:
    metier_info = METIERS.get(joueur["metier"], METIERS["citoyen"])
    grade_str = GRADES_POLICE[min(joueur["grade"], len(GRADES_POLICE) - 1)]
    total_argent = joueur["argent_cash"] + joueur["argent_banque"]

    # Gang
    gang_info = await db.get_gang_du_joueur(joueur["discord_id"])
    gang_str = f"[{gang_info['tag']}] {gang_info['nom']} — {gang_info['grade']}" if gang_info else "Sans affiliation"

    # Véhicules
    vehicules = await db.get_vehicules(joueur["discord_id"])

    # Maison
    maison = await db.get_maison(joueur["discord_id"])

    # Missions complètes (total)
    nb_missions = await db.compter_missions_completes(joueur["discord_id"])

    # Prison
    prison_str = f"⛓️ En prison ({joueur['minutes_prison']} min)" if joueur["en_prison"] else "✅ Libre"

    embed = discord.Embed(
        title=f"👤 Profil — {joueur['nom']}",
        color=metier_info["color"]
    )
    embed.set_thumbnail(url=discord_user.display_avatar.url)

    # Identité
    embed.add_field(
        name="🪪 Identité",
        value=(
            f"**Métier :** {metier_info['label']}\n"
            f"**Grade :** {grade_str}\n"
            f"**Statut :** {prison_str}"
        ),
        inline=True
    )

    # Finances
    embed.add_field(
        name="💰 Finances",
        value=(
            f"💵 Cash : `${joueur['argent_cash']:,}`\n"
            f"🏦 Banque : `${joueur['argent_banque']:,}`\n"
            f"₿ BTC : `{joueur['crypto_btc']:.4f}`\n"
            f"{etoiles_richesse(total_argent)} Total : `${total_argent:,}`"
        ),
        inline=True
    )

    # Besoins RP
    embed.add_field(
        name="📊 État physique",
        value=(
            f"❤️ `{barre(joueur['sante'])}` {joueur['sante']}/100\n"
            f"🍔 `{barre(joueur['faim'])}` {joueur['faim']}/100\n"
            f"💧 `{barre(joueur['soif'])}` {joueur['soif']}/100"
        ),
        inline=False
    )

    # Possessions
    embed.add_field(
        name="🚗 Véhicules",
        value=f"{len(vehicules)} véhicule(s)" if vehicules else "*Aucun*",
        inline=True
    )
    embed.add_field(
        name="🏠 Propriété",
        value=maison["adresse"] if maison else "*Sans propriété*",
        inline=True
    )
    embed.add_field(
        name="👥 Gang",
        value=gang_str,
        inline=True
    )

    # Stats
    embed.add_field(
        name="🏆 Missions complètes",
        value=f"`{nb_missions}` missions réussies",
        inline=True
    )

    embed.set_footer(text=f"Membre depuis {joueur['created_at'][:10]}")
    return embed


# ─────────────────────────────────────────────────────────────────────────────
#  MISSIONS
# ─────────────────────────────────────────────────────────────────────────────
def mission_status_emoji(m) -> str:
    if m["complete"]:
        return "✅"
    pct = m["progres"] / m["objectif"] * 100
    if pct >= 50:
        return "🔶"
    return "⬜"


async def get_or_generate_missions(joueur_id: str) -> list:
    missions = await db.get_missions_joueur(joueur_id)
    if not missions:
        # Générer de nouvelles missions pour aujourd'hui
        choix = random.sample(POOL_MISSIONS, min(NB_MISSIONS_PAR_JOUR, len(POOL_MISSIONS)))
        await db.creer_missions_journalieres(joueur_id, choix)
        missions = await db.get_missions_joueur(joueur_id)
    return missions


def build_missions_embed(missions, joueur_nom: str) -> discord.Embed:
    completes = sum(1 for m in missions if m["complete"])
    embed = discord.Embed(
        title=f"🎯 Missions Journalières — {joueur_nom}",
        description=f"**{completes}/{len(missions)}** missions complètes aujourd'hui",
        color=COLOR_GOLD
    )
    recompense_totale = sum(m["recompense"] for m in missions if m["complete"])
    recompense_potentielle = sum(m["recompense"] for m in missions)

    for m in missions:
        status = mission_status_emoji(m)
        progres_bar = barre(m["progres"], m["objectif"], 8)
        embed.add_field(
            name=f"{status} {m['description']}",
            value=(
                f"`{progres_bar}` {m['progres']}/{m['objectif']}\n"
                f"💰 Récompense : `${m['recompense']:,}`"
            ),
            inline=False
        )
    embed.add_field(
        name="💎 Gains",
        value=f"Reçu : `${recompense_totale:,}` / Potentiel : `${recompense_potentielle:,}`",
        inline=False
    )
    embed.set_footer(text="🔄 Nouvelles missions chaque jour à minuit")
    return embed


class MissionsView(discord.ui.View):
    def __init__(self, joueur_id: str, joueur_nom: str):
        super().__init__(timeout=120)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom

    @discord.ui.button(label="📊 Avancer une mission", style=discord.ButtonStyle.primary)
    async def avancer(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(AvancerMissionModal(self.joueur_id, self.joueur_nom))

    @discord.ui.button(label="🎁 Réclamer récompenses", style=discord.ButtonStyle.success)
    async def reclamer(self, interaction: discord.Interaction, button: discord.ui.Button):
        missions = await db.get_missions_joueur(self.joueur_id)
        gain_total = 0
        for m in missions:
            if m["complete"] and m["progres"] >= m["objectif"]:
                # Vérifier si déjà récompensé (on marque avec progres = objectif + 1)
                if m["progres"] == m["objectif"]:
                    gain_total += m["recompense"]
                    await db.update_mission_progres(m["id"], m["objectif"] + 1)  # marqué comme réclamé

        if gain_total == 0:
            await interaction.response.send_message(
                "❌ Aucune récompense à réclamer (déjà réclamées ou missions non complètes).", ephemeral=True
            )
            return
        joueur = await db.get_joueur(self.joueur_id)
        await db.update_joueur(self.joueur_id, argent_cash=joueur["argent_cash"] + gain_total)
        await db.ajouter_transaction(self.joueur_id, "gain", gain_total, "Récompenses missions journalières")
        embed = discord.Embed(
            title="🎁 Récompenses réclamées !",
            description=f"Tu as reçu **`${gain_total:,}`** en cash !",
            color=COLOR_SUCCESS
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(label="🔄 Actualiser", style=discord.ButtonStyle.grey)
    async def actualiser(self, interaction: discord.Interaction, button: discord.ui.Button):
        missions = await get_or_generate_missions(self.joueur_id)
        embed = build_missions_embed(missions, self.joueur_nom)
        await interaction.response.edit_message(embed=embed, view=self)


class AvancerMissionModal(discord.ui.Modal, title="📊 Avancer une mission"):
    mission_desc = discord.ui.TextInput(
        label="Mot-clé de la mission (ex: braquage, sms, vol)",
        max_length=30,
        placeholder="ex: braquage"
    )
    progres = discord.ui.TextInput(
        label="Nouveau progrès (valeur numérique)",
        max_length=10,
        placeholder="ex: 1"
    )

    def __init__(self, joueur_id, joueur_nom):
        super().__init__()
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom

    async def on_submit(self, interaction: discord.Interaction):
        try:
            new_prog = int(self.progres.value)
        except ValueError:
            await interaction.response.send_message("❌ Valeur invalide.", ephemeral=True)
            return

        keyword = self.mission_desc.value.lower().strip()
        missions = await db.get_missions_joueur(self.joueur_id)
        found = None
        for m in missions:
            if keyword in m["description"].lower() or keyword in m["type_mission"].lower():
                if not m["complete"]:
                    found = m
                    break

        if not found:
            await interaction.response.send_message(
                "❌ Mission non trouvée ou déjà complète.", ephemeral=True
            )
            return

        new_prog = min(new_prog, found["objectif"])
        await db.update_mission_progres(found["id"], new_prog)

        if new_prog >= found["objectif"]:
            await interaction.response.send_message(
                f"✅ Mission **'{found['description']}'** complète ! Réclame ta récompense `${found['recompense']:,}`.", ephemeral=True
            )
        else:
            await interaction.response.send_message(
                f"📊 Progrès : `{new_prog}/{found['objectif']}`", ephemeral=True
            )


# ─────────────────────────────────────────────────────────────────────────────
#  TOP JOUEURS
# ─────────────────────────────────────────────────────────────────────────────
async def build_top_embed() -> discord.Embed:
    import aiosqlite
    from config import DATABASE_PATH
    async with aiosqlite.connect(DATABASE_PATH) as db_conn:
        db_conn.row_factory = aiosqlite.Row
        async with db_conn.execute(
            "SELECT *, (argent_cash + argent_banque) as total FROM joueurs ORDER BY total DESC LIMIT 10"
        ) as cur:
            tops = await cur.fetchall()

    embed = discord.Embed(title="🏆 Top 10 — Joueurs les plus riches", color=COLOR_GOLD)
    medals = ["🥇", "🥈", "🥉"]
    for i, j in enumerate(tops, 1):
        medal = medals[i-1] if i <= 3 else f"#{i}"
        metier_info = METIERS.get(j["metier"], METIERS["citoyen"])
        embed.add_field(
            name=f"{medal} {j['nom']}",
            value=f"{metier_info['label']} | 💰 `${j['total']:,}`",
            inline=False
        )
    return embed


# ─────────────────────────────────────────────────────────────────────────────
#  COG
# ─────────────────────────────────────────────────────────────────────────────
class ProfilCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="profil", description="👤 Voir ton profil RP complet")
    @app_commands.describe(joueur="Voir le profil d'un autre joueur (optionnel)")
    async def profil(self, interaction: discord.Interaction, joueur: discord.Member = None):
        cible = joueur or interaction.user
        j = await db.get_or_create_joueur(str(cible.id), cible.display_name)
        embed = await build_profil_embed(j, cible)
        await interaction.response.send_message(embed=embed, ephemeral=(joueur is None))

    @app_commands.command(name="missions", description="🎯 Tes missions journalières")
    async def missions(self, interaction: discord.Interaction):
        await db.get_or_create_joueur(str(interaction.user.id), interaction.user.display_name)
        missions = await get_or_generate_missions(str(interaction.user.id))
        embed = build_missions_embed(missions, interaction.user.display_name)
        view = MissionsView(str(interaction.user.id), interaction.user.display_name)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    @app_commands.command(name="top", description="🏆 Classement des joueurs les plus riches")
    async def top(self, interaction: discord.Interaction):
        embed = await build_top_embed()
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="stats", description="📊 Tes statistiques globales")
    async def stats(self, interaction: discord.Interaction):
        joueur = await db.get_or_create_joueur(str(interaction.user.id), interaction.user.display_name)
        vehicules = await db.get_vehicules(str(interaction.user.id))
        items = await db.get_inventaire(str(interaction.user.id))
        missions_ok = await db.compter_missions_completes(str(interaction.user.id))
        total_items = sum(r["quantite"] for r in items)

        embed = discord.Embed(title=f"📊 Stats — {joueur['nom']}", color=COLOR_MAIN)
        embed.add_field(name="💰 Fortune totale", value=f"`${joueur['argent_cash'] + joueur['argent_banque']:,}`", inline=True)
        embed.add_field(name="🚗 Véhicules", value=str(len(vehicules)), inline=True)
        embed.add_field(name="📦 Items en stock", value=str(total_items), inline=True)
        embed.add_field(name="🎯 Missions complètes", value=str(missions_ok), inline=True)
        embed.add_field(name="❤️ Santé", value=f"{joueur['sante']}/100", inline=True)
        embed.add_field(name="⛓️ Prison", value="Oui" if joueur["en_prison"] else "Non", inline=True)
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot):
    await bot.add_cog(ProfilCog(bot))
