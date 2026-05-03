"""
Imperiale RP — Cog /metier
Tablette professionnelle par métier : Police (MDT), Ambulance, Mécanicien, Taxi, Banque
"""
import discord
from discord import app_commands
from discord.ext import commands
import random

import database as db
from config import (
    COLOR_POLICE, COLOR_SAMU, COLOR_MAIN, COLOR_SUCCESS, COLOR_ERROR, COLOR_GOLD,
    METIERS, GRADES_POLICE
)


# ─────────────────────────────────────────────────────────────────────────────
#  Helpers
# ─────────────────────────────────────────────────────────────────────────────
def get_color(metier: str) -> int:
    return METIERS.get(metier, {}).get("color", COLOR_MAIN)


# ─────────────────────────────────────────────────────────────────────────────
#  POLICE — MDT (Mobile Data Terminal)
# ─────────────────────────────────────────────────────────────────────────────
class PoliceMDTView(discord.ui.View):
    def __init__(self, joueur_id, joueur_nom):
        super().__init__(timeout=180)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom

    def _mdt_embed(self, joueur):
        grade = GRADES_POLICE[min(joueur["grade"], len(GRADES_POLICE) - 1)]
        embed = discord.Embed(
            title="🚓 MDT — Terminal Police",
            description=f"**Officier :** {self.joueur_nom}\n**Grade :** {grade}",
            color=COLOR_POLICE
        )
        embed.add_field(name="📁 Dossiers", value="Consulter les dossiers criminels", inline=True)
        embed.add_field(name="📋 Mandats", value="Émettre / consulter des mandats", inline=True)
        embed.add_field(name="⛓️ Arrêter", value="Mettre en prison un suspect", inline=True)
        embed.set_footer(text="🚓 Police Nationale — Imperiale RP")
        return embed

    @discord.ui.button(label="📁 Dossiers", style=discord.ButtonStyle.primary, row=0)
    async def dossiers(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(RechercheDossierModal(self.joueur_id))

    @discord.ui.button(label="📋 Émettre mandat", style=discord.ButtonStyle.danger, row=0)
    async def mandat(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(MandatModal(self.joueur_id))

    @discord.ui.button(label="📝 Créer dossier", style=discord.ButtonStyle.secondary, row=0)
    async def creer_dossier(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(CreerDossierModal(self.joueur_id))

    @discord.ui.button(label="⛓️ Emprisonner", style=discord.ButtonStyle.danger, row=1)
    async def emprisonner(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(EmprisonnerModal(self.joueur_id, interaction.guild))

    @discord.ui.button(label="🔓 Libérer", style=discord.ButtonStyle.success, row=1)
    async def liberer(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(LibererModal())

    @discord.ui.button(label="💰 Amende", style=discord.ButtonStyle.grey, row=1)
    async def amende(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(AmendeModal(self.joueur_id))


class RechercheDossierModal(discord.ui.Modal, title="🔍 Recherche dans le MDT"):
    suspect = discord.ui.TextInput(label="ID Discord du suspect", max_length=20)

    def __init__(self, officier_id):
        super().__init__()
        self.officier_id = officier_id

    async def on_submit(self, interaction: discord.Interaction):
        dossiers = await db.get_dossiers_suspect(self.suspect.value)
        mandats = await db.get_mandats_actifs(self.suspect.value)
        embed = discord.Embed(title=f"📁 Dossier — ID: {self.suspect.value}", color=COLOR_POLICE)
        if not dossiers:
            embed.add_field(name="Casier", value="*Aucun antécédent.*", inline=False)
        else:
            for d in dossiers[:5]:
                embed.add_field(
                    name=f"📄 {d['motif']} — {d['created_at'][:10]} [{d['statut']}]",
                    value=d['details'] or "Aucun détail",
                    inline=False
                )
        if mandats:
            embed.add_field(
                name="⚠️ MANDAT ACTIF",
                value="\n".join(f"• {m['raison']}" for m in mandats),
                inline=False
            )
        await interaction.response.send_message(embed=embed, ephemeral=True)


class CreerDossierModal(discord.ui.Modal, title="📝 Créer un dossier"):
    suspect = discord.ui.TextInput(label="ID Discord du suspect", max_length=20)
    motif = discord.ui.TextInput(label="Motif", max_length=100)
    details = discord.ui.TextInput(label="Détails", style=discord.TextStyle.paragraph, required=False, max_length=500)

    def __init__(self, officier_id):
        super().__init__()
        self.officier_id = officier_id

    async def on_submit(self, interaction: discord.Interaction):
        await db.creer_dossier(self.suspect.value, self.officier_id, self.motif.value, self.details.value or "")
        await interaction.response.send_message(
            f"✅ Dossier créé pour `{self.suspect.value}` — Motif: {self.motif.value}", ephemeral=True
        )


class MandatModal(discord.ui.Modal, title="📋 Émettre un mandat d'arrêt"):
    suspect = discord.ui.TextInput(label="ID Discord du suspect", max_length=20)
    raison = discord.ui.TextInput(label="Raison du mandat", max_length=200)

    def __init__(self, officier_id):
        super().__init__()
        self.officier_id = officier_id

    async def on_submit(self, interaction: discord.Interaction):
        await db.creer_mandat(self.suspect.value, self.officier_id, self.raison.value)
        await interaction.response.send_message(
            f"✅ Mandat émis contre `{self.suspect.value}`.", ephemeral=True
        )


class EmprisonnerModal(discord.ui.Modal, title="⛓️ Emprisonner un suspect"):
    suspect = discord.ui.TextInput(label="ID Discord du suspect", max_length=20)
    minutes = discord.ui.TextInput(label="Durée (minutes)", max_length=4, default="10")
    raison = discord.ui.TextInput(label="Raison", max_length=100)

    def __init__(self, officier_id, guild):
        super().__init__()
        self.officier_id = officier_id
        self.guild = guild

    async def on_submit(self, interaction: discord.Interaction):
        try:
            mins = int(self.minutes.value)
            assert 1 <= mins <= 120
        except (ValueError, AssertionError):
            await interaction.response.send_message("❌ Durée invalide (1–120 min).", ephemeral=True)
            return
        await db.update_joueur(self.suspect.value, en_prison=1, minutes_prison=mins)
        await db.creer_dossier(self.suspect.value, self.officier_id, f"Emprisonnement {mins}min", self.raison.value)
        embed = discord.Embed(
            title="⛓️ Suspect emprisonné",
            description=f"ID: `{self.suspect.value}`\nDurée: **{mins} minutes**\nRaison: {self.raison.value}",
            color=COLOR_POLICE
        )
        await interaction.response.send_message(embed=embed)


class LibererModal(discord.ui.Modal, title="🔓 Libérer un prisonnier"):
    suspect = discord.ui.TextInput(label="ID Discord du prisonnier", max_length=20)

    async def on_submit(self, interaction: discord.Interaction):
        await db.update_joueur(self.suspect.value, en_prison=0, minutes_prison=0)
        await interaction.response.send_message(
            f"✅ `{self.suspect.value}` libéré.", ephemeral=True
        )


class AmendeModal(discord.ui.Modal, title="💰 Infliger une amende"):
    suspect = discord.ui.TextInput(label="ID Discord du suspect", max_length=20)
    montant = discord.ui.TextInput(label="Montant ($)", max_length=8)
    raison = discord.ui.TextInput(label="Raison", max_length=100)

    def __init__(self, officier_id):
        super().__init__()
        self.officier_id = officier_id

    async def on_submit(self, interaction: discord.Interaction):
        try:
            montant = int(self.montant.value)
            assert montant > 0
        except (ValueError, AssertionError):
            await interaction.response.send_message("❌ Montant invalide.", ephemeral=True)
            return
        joueur = await db.get_joueur(self.suspect.value)
        if not joueur:
            await interaction.response.send_message("❌ Joueur introuvable.", ephemeral=True)
            return
        deduction = min(montant, joueur["argent_cash"])
        await db.update_joueur(self.suspect.value, argent_cash=joueur["argent_cash"] - deduction)
        await db.ajouter_transaction(self.suspect.value, "amende", deduction, self.raison.value)
        await interaction.response.send_message(
            f"✅ Amende de `${deduction:,}` infligée. Raison: {self.raison.value}", ephemeral=True
        )


# ─────────────────────────────────────────────────────────────────────────────
#  AMBULANCE / SAMU
# ─────────────────────────────────────────────────────────────────────────────
class AmbulanceView(discord.ui.View):
    def __init__(self, joueur_id, joueur_nom):
        super().__init__(timeout=120)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom

    def _embed(self, joueur):
        grade = GRADES_POLICE[min(joueur["grade"], 2)]
        embed = discord.Embed(
            title="🚑 Tablette SAMU",
            description=f"**Médecin :** {self.joueur_nom} | **Grade :** {grade}",
            color=COLOR_SAMU
        )
        embed.add_field(name="Soigner", value="Restaurer la santé d'un joueur", inline=True)
        embed.add_field(name="Ambulance", value="Déclarer une intervention", inline=True)
        return embed

    @discord.ui.button(label="❤️ Soigner joueur", style=discord.ButtonStyle.success, row=0)
    async def soigner(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(SoignerModal(self.joueur_id))

    @discord.ui.button(label="🚑 Intervention", style=discord.ButtonStyle.primary, row=0)
    async def intervention(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(InterventionModal())

    @discord.ui.button(label="💊 Prescrire médicaments", style=discord.ButtonStyle.secondary, row=0)
    async def prescrire(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(PrescriptionModal(self.joueur_id))


class SoignerModal(discord.ui.Modal, title="❤️ Soigner un joueur"):
    patient = discord.ui.TextInput(label="ID Discord du patient", max_length=20)
    soin = discord.ui.TextInput(label="Points de santé à restaurer", max_length=3, default="50")

    def __init__(self, medecin_id):
        super().__init__()
        self.medecin_id = medecin_id

    async def on_submit(self, interaction: discord.Interaction):
        try:
            pts = int(self.soin.value)
            assert 1 <= pts <= 100
        except (ValueError, AssertionError):
            await interaction.response.send_message("❌ Valeur invalide.", ephemeral=True)
            return
        joueur = await db.get_joueur(self.patient.value)
        if not joueur:
            await interaction.response.send_message("❌ Joueur introuvable.", ephemeral=True)
            return
        new_sante = min(100, joueur["sante"] + pts)
        await db.update_joueur(self.patient.value, sante=new_sante)
        embed = discord.Embed(
            title="❤️ Soin effectué",
            description=f"Patient `{joueur['nom']}` soigné\n+{pts} santé → **{new_sante}/100**",
            color=COLOR_SAMU
        )
        await interaction.response.send_message(embed=embed)


class InterventionModal(discord.ui.Modal, title="🚑 Nouvelle intervention"):
    localisation = discord.ui.TextInput(label="Localisation", max_length=100)
    description = discord.ui.TextInput(label="Description de l'urgence", style=discord.TextStyle.paragraph, max_length=300)

    async def on_submit(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🚨 Alerte SAMU — Intervention",
            color=COLOR_SAMU
        )
        embed.add_field(name="📍 Lieu", value=self.localisation.value, inline=False)
        embed.add_field(name="📋 Urgence", value=self.description.value, inline=False)
        embed.set_footer(text=f"Déclaré par {interaction.user.display_name}")
        await interaction.response.send_message(embed=embed)


class PrescriptionModal(discord.ui.Modal, title="💊 Prescrire des médicaments"):
    patient = discord.ui.TextInput(label="ID Discord du patient", max_length=20)
    medicament = discord.ui.TextInput(label="Médicament (ex: bandage, kit_medical)", max_length=30)
    quantite = discord.ui.TextInput(label="Quantité", max_length=3, default="1")

    def __init__(self, medecin_id):
        super().__init__()
        self.medecin_id = medecin_id

    async def on_submit(self, interaction: discord.Interaction):
        try:
            qty = int(self.quantite.value)
        except ValueError:
            qty = 1
        med = self.medicament.value.strip().lower()
        from config import ITEMS_CATALOG
        if med not in ITEMS_CATALOG or ITEMS_CATALOG[med]["cat"] != "medical":
            await interaction.response.send_message(
                "❌ Médicament inconnu (utilise: bandage, kit_medical, morphine).", ephemeral=True
            )
            return
        dest = await db.get_joueur(self.patient.value)
        if not dest:
            await interaction.response.send_message("❌ Patient introuvable.", ephemeral=True)
            return
        await db.ajouter_item(self.patient.value, med, qty)
        info = ITEMS_CATALOG[med]
        await interaction.response.send_message(
            f"✅ `{qty}x {info['emoji']} {info['nom']}` prescrit à `{dest['nom']}`.", ephemeral=True
        )


# ─────────────────────────────────────────────────────────────────────────────
#  MÉCANICIEN
# ─────────────────────────────────────────────────────────────────────────────
class MecanicienView(discord.ui.View):
    def __init__(self, joueur_id, joueur_nom):
        super().__init__(timeout=120)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom

    @discord.ui.button(label="🔧 Réparer véhicule", style=discord.ButtonStyle.primary)
    async def reparer(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(ReparerModal(self.joueur_id))

    @discord.ui.button(label="🚗 Modifier véhicule", style=discord.ButtonStyle.secondary)
    async def modifier(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title="🚗 Modifications véhicule",
            description=(
                "**Disponible :**\n"
                "🎨 Peinture : +500$\n"
                "⚡ Turbo : +2500$\n"
                "🔊 Système audio : +800$\n"
                "🛞 Jantes custom : +1200$\n"
                "💨 Nitro : +3000$"
            ),
            color=0xF4A261
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(label="💰 Facturer client", style=discord.ButtonStyle.success)
    async def facturer(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(FactureModal(self.joueur_id))


class ReparerModal(discord.ui.Modal, title="🔧 Réparer un véhicule"):
    client = discord.ui.TextInput(label="ID Discord du client", max_length=20)
    description = discord.ui.TextInput(label="Description de la panne", max_length=200)
    prix = discord.ui.TextInput(label="Prix de la réparation ($)", max_length=8)

    def __init__(self, mec_id):
        super().__init__()
        self.mec_id = mec_id

    async def on_submit(self, interaction: discord.Interaction):
        try:
            prix = int(self.prix.value)
        except ValueError:
            await interaction.response.send_message("❌ Prix invalide.", ephemeral=True)
            return
        client = await db.get_joueur(self.client.value)
        if not client:
            await interaction.response.send_message("❌ Client introuvable.", ephemeral=True)
            return
        if client["argent_cash"] < prix:
            await interaction.response.send_message("❌ Client sans fonds suffisants.", ephemeral=True)
            return
        await db.update_joueur(self.client.value, argent_cash=client["argent_cash"] - prix)
        mec = await db.get_joueur(self.mec_id)
        await db.update_joueur(self.mec_id, argent_cash=mec["argent_cash"] + prix)
        embed = discord.Embed(
            title="🔧 Réparation effectuée",
            description=f"Véhicule réparé pour `{client['nom']}`\n💰 Payé : `${prix:,}`",
            color=0xF4A261
        )
        await interaction.response.send_message(embed=embed)


class FactureModal(discord.ui.Modal, title="💰 Facturer un client"):
    client = discord.ui.TextInput(label="ID Discord du client", max_length=20)
    service = discord.ui.TextInput(label="Service rendu", max_length=100)
    montant = discord.ui.TextInput(label="Montant ($)", max_length=8)

    def __init__(self, mec_id):
        super().__init__()
        self.mec_id = mec_id

    async def on_submit(self, interaction: discord.Interaction):
        try:
            m = int(self.montant.value)
        except ValueError:
            await interaction.response.send_message("❌ Montant invalide.", ephemeral=True)
            return
        client = await db.get_joueur(self.client.value)
        if not client or client["argent_cash"] < m:
            await interaction.response.send_message("❌ Paiement impossible.", ephemeral=True)
            return
        mec = await db.get_joueur(self.mec_id)
        await db.update_joueur(self.client.value, argent_cash=client["argent_cash"] - m)
        await db.update_joueur(self.mec_id, argent_cash=mec["argent_cash"] + m)
        await interaction.response.send_message(
            f"✅ Facture de `${m:,}` encaissée pour : {self.service.value}", ephemeral=True
        )


# ─────────────────────────────────────────────────────────────────────────────
#  TAXI
# ─────────────────────────────────────────────────────────────────────────────
class TaxiView(discord.ui.View):
    def __init__(self, joueur_id, joueur_nom):
        super().__init__(timeout=120)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom

    @discord.ui.button(label="🚕 Prendre une course", style=discord.ButtonStyle.primary)
    async def course(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(CourseModal(self.joueur_id))

    @discord.ui.button(label="📊 Stats du jour", style=discord.ButtonStyle.secondary)
    async def stats(self, interaction: discord.Interaction, button: discord.ui.Button):
        courses = random.randint(2, 15)
        gains = courses * random.randint(50, 200)
        embed = discord.Embed(title="🚕 Stats Taxi — Aujourd'hui", color=COLOR_GOLD)
        embed.add_field(name="Courses", value=str(courses), inline=True)
        embed.add_field(name="Gains", value=f"${gains:,}", inline=True)
        embed.add_field(name="KM parcourus", value=f"{random.randint(20, 200)} km", inline=True)
        await interaction.response.send_message(embed=embed, ephemeral=True)


class CourseModal(discord.ui.Modal, title="🚕 Nouvelle course"):
    client = discord.ui.TextInput(label="ID Discord du client", max_length=20)
    destination = discord.ui.TextInput(label="Destination", max_length=100)
    prix = discord.ui.TextInput(label="Prix de la course ($)", max_length=6, default="50")

    def __init__(self, taxi_id):
        super().__init__()
        self.taxi_id = taxi_id

    async def on_submit(self, interaction: discord.Interaction):
        try:
            prix = int(self.prix.value)
        except ValueError:
            await interaction.response.send_message("❌ Prix invalide.", ephemeral=True)
            return
        client = await db.get_joueur(self.client.value)
        if not client or client["argent_cash"] < prix:
            await interaction.response.send_message("❌ Client introuvable ou fonds insuffisants.", ephemeral=True)
            return
        taxi = await db.get_joueur(self.taxi_id)
        await db.update_joueur(self.client.value, argent_cash=client["argent_cash"] - prix)
        await db.update_joueur(self.taxi_id, argent_cash=taxi["argent_cash"] + prix)
        embed = discord.Embed(
            title="🚕 Course terminée",
            description=f"**Destination :** {self.destination.value}\n**Client :** `{client['nom']}`\n**Gain :** `${prix}`",
            color=COLOR_GOLD
        )
        await interaction.response.send_message(embed=embed)


# ─────────────────────────────────────────────────────────────────────────────
#  COG
# ─────────────────────────────────────────────────────────────────────────────
class MetierCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="metier", description="💼 Ouvre ta tablette professionnelle")
    async def metier(self, interaction: discord.Interaction):
        joueur = await db.get_or_create_joueur(
            str(interaction.user.id), interaction.user.display_name
        )
        metier = joueur["metier"]
        info = METIERS.get(metier, METIERS["citoyen"])

        if metier == "police":
            embed = discord.Embed(
                title="🚓 MDT — Terminal Police",
                description=f"Officier **{interaction.user.display_name}** | Grade: {GRADES_POLICE[min(joueur['grade'], len(GRADES_POLICE)-1)]}",
                color=COLOR_POLICE
            )
            view = PoliceMDTView(str(interaction.user.id), interaction.user.display_name)

        elif metier == "ambulance":
            embed = discord.Embed(
                title="🚑 Tablette SAMU",
                description=f"Médecin **{interaction.user.display_name}**",
                color=COLOR_SAMU
            )
            view = AmbulanceView(str(interaction.user.id), interaction.user.display_name)

        elif metier == "mecanicien":
            embed = discord.Embed(
                title="🔧 Tablette Mécanicien",
                description=f"Mécanicien **{interaction.user.display_name}**",
                color=0xF4A261
            )
            view = MecanicienView(str(interaction.user.id), interaction.user.display_name)

        elif metier == "taxi":
            embed = discord.Embed(
                title="🚕 Application Taxi",
                description=f"Chauffeur **{interaction.user.display_name}**",
                color=COLOR_GOLD
            )
            view = TaxiView(str(interaction.user.id), interaction.user.display_name)

        else:
            embed = discord.Embed(
                title=f"{info['label']}",
                description=f"Tu es **{info['label']}**.\nAucune tablette professionnelle disponible pour ce métier.",
                color=info["color"]
            )
            embed.add_field(
                name="💡 Pour changer de métier",
                value="Contacte un administrateur ou utilise `/changer_metier`.",
                inline=False
            )
            view = discord.ui.View()

        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    @app_commands.command(name="changer_metier", description="🔄 Changer de métier")
    async def changer_metier(self, interaction: discord.Interaction):
        await db.get_or_create_joueur(str(interaction.user.id), interaction.user.display_name)
        view = ChoixMetierView(str(interaction.user.id))
        embed = discord.Embed(
            title="🔄 Choisir un métier",
            description="Sélectionne ton métier RP. Ce choix peut être modifié par un admin.",
            color=COLOR_MAIN
        )
        for m, info in METIERS.items():
            embed.add_field(
                name=info["label"],
                value=f"Salaire : `${info['salaire']:,}/h`",
                inline=True
            )
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    @app_commands.command(name="salaire", description="💵 Percevoir ton salaire")
    async def salaire(self, interaction: discord.Interaction):
        joueur = await db.get_or_create_joueur(str(interaction.user.id), interaction.user.display_name)
        info = METIERS.get(joueur["metier"], METIERS["citoyen"])
        sal = info["salaire"]
        if sal == 0:
            await interaction.response.send_message("❌ Ton métier ne verse pas de salaire officiel.", ephemeral=True)
            return
        await db.update_joueur(str(interaction.user.id), argent_banque=joueur["argent_banque"] + sal)
        await db.ajouter_transaction(str(interaction.user.id), "salaire", sal, f"Salaire {info['label']}")
        embed = discord.Embed(
            title="💵 Salaire reçu !",
            description=f"**{info['label']}** — `${sal:,}` versé en banque.",
            color=COLOR_SUCCESS
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="admin_metier", description="[ADMIN] Changer le métier d'un joueur")
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.describe(joueur="@Joueur", metier_id="Nom du métier (citoyen, police, ambulance...)")
    async def admin_metier(self, interaction: discord.Interaction, joueur: discord.Member, metier_id: str):
        if metier_id not in METIERS:
            await interaction.response.send_message(
                f"❌ Métier inconnu. Options: {', '.join(METIERS.keys())}", ephemeral=True
            )
            return
        await db.get_or_create_joueur(str(joueur.id), joueur.display_name)
        await db.update_joueur(str(joueur.id), metier=metier_id, grade=0)
        info = METIERS[metier_id]
        await interaction.response.send_message(
            f"✅ {joueur.mention} est maintenant **{info['label']}**.", ephemeral=True
        )


class ChoixMetierView(discord.ui.View):
    def __init__(self, joueur_id):
        super().__init__(timeout=60)
        self.joueur_id = joueur_id
        options = [
            discord.SelectOption(label=info["label"], value=m, description=f"Salaire: ${info['salaire']}/h")
            for m, info in METIERS.items()
            if m != "dealer"  # dealer ne se choisit pas librement
        ]
        select = discord.ui.Select(placeholder="Choisir un métier...", options=options)
        select.callback = self._select_callback
        self.add_item(select)

    async def _select_callback(self, interaction: discord.Interaction):
        metier = interaction.data["values"][0]
        await db.update_joueur(self.joueur_id, metier=metier, grade=0)
        info = METIERS[metier]
        await interaction.response.send_message(
            f"✅ Métier changé : **{info['label']}**", ephemeral=True
        )


async def setup(bot):
    await bot.add_cog(MetierCog(bot))
