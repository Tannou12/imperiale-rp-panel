"""
Imperiale RP — Cog /actions
Braquages, vols, drogues avec mini-jeux Discord
Alertes radio police en temps réel
"""
import discord
from discord import app_commands
from discord.ext import commands
import random
import asyncio
import string

import database as db
from config import (
    COLOR_CRIME, COLOR_POLICE, COLOR_SUCCESS, COLOR_ERROR,
    BRAQUAGES, DROGUES_RECETTES, ITEMS_CATALOG
)

# ─────────────────────────────────────────────────────────────────────────────
#  Helpers
# ─────────────────────────────────────────────────────────────────────────────
def risque_alerte(risque: int) -> bool:
    """Renvoie True si la police est alertée (basé sur % de risque)."""
    return random.randint(1, 100) <= risque


async def alerter_police(guild: discord.Guild, message: str):
    """Envoie une alerte radio dans le canal police s'il existe."""
    canal_police = discord.utils.get(guild.text_channels, name="radio-police")
    if canal_police:
        embed = discord.Embed(
            title="🚨 ALERTE RADIO — PATROUILLE",
            description=message,
            color=COLOR_POLICE
        )
        embed.set_footer(text="📡 Signal reçu — Unités au rapport")
        await canal_police.send(embed=embed)


# ─────────────────────────────────────────────────────────────────────────────
#  VUE PRINCIPALE — Menu Actions
# ─────────────────────────────────────────────────────────────────────────────
class ActionsView(discord.ui.View):
    def __init__(self, joueur_id: str, joueur_nom: str, guild: discord.Guild):
        super().__init__(timeout=120)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom
        self.guild = guild

    def _main_embed(self):
        embed = discord.Embed(
            title="⚡ Actions — Zone Criminelle",
            description=(
                "**Attention :** Chaque action comporte des risques.\n"
                "La police peut être alertée à tout moment.\n\n"
                "🎭 *La discrétion est ta meilleure alliée.*"
            ),
            color=COLOR_CRIME
        )
        embed.add_field(name="🏪 Braquages", value="Épicerie, Station, Bijouterie, Banque, Fourgon", inline=False)
        embed.add_field(name="👛 Vol à la tire", value="Voler un passant au hasard", inline=False)
        embed.add_field(name="💊 Drogues", value="Produire et vendre de la drogue", inline=False)
        embed.set_footer(text="⚠️ Activité illégale — Risque d'emprisonnement")
        return embed

    @discord.ui.button(label="🏪 Braquages", style=discord.ButtonStyle.danger, row=0)
    async def braquages(self, interaction: discord.Interaction, button: discord.ui.Button):
        view = BraquagesView(self.joueur_id, self.joueur_nom, self.guild)
        await interaction.response.edit_message(embed=view._embed(), view=view)

    @discord.ui.button(label="👛 Vol à la tire", style=discord.ButtonStyle.danger, row=0)
    async def vol(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._faire_vol(interaction)

    @discord.ui.button(label="💊 Drogues", style=discord.ButtonStyle.danger, row=0)
    async def drogues(self, interaction: discord.Interaction, button: discord.ui.Button):
        view = DroguesView(self.joueur_id, self.joueur_nom, self.guild)
        await interaction.response.edit_message(embed=view._embed(), view=view)

    @discord.ui.button(label="🔍 Filature", style=discord.ButtonStyle.secondary, row=1)
    async def filature(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(FilatureModal(self.joueur_id))

    async def _faire_vol(self, interaction: discord.Interaction):
        joueur = await db.get_joueur(self.joueur_id)
        if joueur["en_prison"]:
            await interaction.response.send_message("⛓️ Tu es en prison.", ephemeral=True)
            return

        # Mini-jeu : deviner un chiffre
        secret = random.randint(1, 5)
        view = MiniJeuVolView(self.joueur_id, self.joueur_nom, self.guild, secret)
        embed = discord.Embed(
            title="👛 Vol à la tire — Mini-jeu",
            description=(
                "Tu repères une cible dans la rue...\n\n"
                "**Choisis une poche (1 à 5)** pour tenter de voler la bonne !\n"
                "Sois rapide, la cible ne va pas attendre."
            ),
            color=COLOR_CRIME
        )
        await interaction.response.edit_message(embed=embed, view=view)


# ─────────────────────────────────────────────────────────────────────────────
#  MINI-JEU — Vol à la tire (5 boutons, 1 gagnant)
# ─────────────────────────────────────────────────────────────────────────────
class MiniJeuVolView(discord.ui.View):
    def __init__(self, joueur_id, joueur_nom, guild, secret: int):
        super().__init__(timeout=30)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom
        self.guild = guild
        self.secret = secret
        for i in range(1, 6):
            btn = discord.ui.Button(label=str(i), style=discord.ButtonStyle.secondary)
            btn.callback = self._make_callback(i)
            self.add_item(btn)

    def _make_callback(self, choix: int):
        async def callback(interaction: discord.Interaction):
            if interaction.user.id != int(self.joueur_id):
                await interaction.response.send_message("❌ Ce n'est pas ton action.", ephemeral=True)
                return
            self.stop()
            joueur = await db.get_joueur(self.joueur_id)
            if choix == self.secret:
                gain = random.randint(50, 300)
                await db.update_joueur(self.joueur_id, argent_cash=joueur["argent_cash"] + gain)
                await db.ajouter_transaction(self.joueur_id, "gain", gain, "Vol à la tire réussi")
                embed = discord.Embed(
                    title="✅ Vol réussi !",
                    description=f"Tu as visé la bonne poche !\n💵 `+${gain}` récupérés.",
                    color=COLOR_SUCCESS
                )
                if risque_alerte(25):
                    await alerter_police(
                        interaction.guild,
                        f"🚨 **Vol à la tire** signalé en centre-ville. Suspect en fuite."
                    )
            else:
                deduction = random.randint(0, 200)
                new_cash = max(0, joueur["argent_cash"] - deduction)
                await db.update_joueur(self.joueur_id, argent_cash=new_cash)
                fuite_msg = f"Tu as perdu `${deduction}` en fuyant." if deduction > 0 else "Tu t'en es sorti sans dommage."
                embed = discord.Embed(
                    title="❌ Raté !",
                    description=f"Mauvaise poche... La cible t'a remarqué !\n{fuite_msg}",
                    color=COLOR_ERROR
                )
                if risque_alerte(40):
                    await alerter_police(
                        interaction.guild,
                        f"🚨 **Tentative de vol** signalée. Suspect décrit comme suspect."
                    )
            # retour au menu
            view = ActionsView(self.joueur_id, self.joueur_nom, interaction.guild)
            embed.add_field(name="↩️", value="Retour au menu actions", inline=False)
            await interaction.response.edit_message(embed=embed, view=view)
        return callback


# ─────────────────────────────────────────────────────────────────────────────
#  BRAQUAGES
# ─────────────────────────────────────────────────────────────────────────────
class BraquagesView(discord.ui.View):
    def __init__(self, joueur_id, joueur_nom, guild):
        super().__init__(timeout=120)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom
        self.guild = guild

    def _embed(self):
        embed = discord.Embed(title="🏪 Braquages disponibles", color=COLOR_CRIME)
        for key, b in BRAQUAGES.items():
            embed.add_field(
                name=f"{b['nom']} {b['difficulte']}",
                value=(
                    f"👥 {b['joueurs']} joueur(s) min\n"
                    f"💰 ${b['gain_min']:,}–${b['gain_max']:,}\n"
                    f"⚠️ Risque : {b['risque']}%"
                ),
                inline=True
            )
        return embed

    @discord.ui.button(label="🏪 Épicerie", style=discord.ButtonStyle.danger, row=0)
    async def b_epicerie(self, i, b): await self._lancer_braquage(i, "epicerie")

    @discord.ui.button(label="⛽ Station", style=discord.ButtonStyle.danger, row=0)
    async def b_station(self, i, b): await self._lancer_braquage(i, "station")

    @discord.ui.button(label="💎 Bijouterie", style=discord.ButtonStyle.danger, row=1)
    async def b_bijouterie(self, i, b): await self._lancer_braquage(i, "bijouterie")

    @discord.ui.button(label="🏦 Banque", style=discord.ButtonStyle.danger, row=1)
    async def b_banque(self, i, b): await self._lancer_braquage(i, "banque")

    @discord.ui.button(label="🚐 Fourgon", style=discord.ButtonStyle.danger, row=2)
    async def b_fourgon(self, i, b): await self._lancer_braquage(i, "fourgon")

    @discord.ui.button(label="↩️ Retour", style=discord.ButtonStyle.grey, row=2)
    async def retour(self, interaction: discord.Interaction, button: discord.ui.Button):
        view = ActionsView(self.joueur_id, self.joueur_nom, self.guild)
        await interaction.response.edit_message(embed=view._main_embed(), view=view)

    async def _lancer_braquage(self, interaction: discord.Interaction, type_braquage: str):
        joueur = await db.get_joueur(self.joueur_id)
        if joueur["en_prison"]:
            await interaction.response.send_message("⛓️ Tu es en prison.", ephemeral=True)
            return
        b = BRAQUAGES[type_braquage]
        # Mini-jeu crack du code
        code_secret = "".join(random.choices(string.digits, k=4))
        view = BraquageMiniJeuView(
            self.joueur_id, self.joueur_nom, self.guild,
            type_braquage, code_secret
        )
        embed = discord.Embed(
            title=f"🔓 {b['nom']} — Crack du coffre",
            description=(
                f"{b['description']}\n\n"
                "**Mini-jeu :** Craque le code du coffre !\n"
                "Entre un code à 4 chiffres. Tu as **3 tentatives**.\n\n"
                "🟢 Bonne position & bon chiffre\n"
                "🟡 Bon chiffre, mauvaise position\n"
                "🔴 Chiffre absent"
            ),
            color=COLOR_CRIME
        )
        embed.add_field(name="💰 Gain potentiel", value=f"`${b['gain_min']:,}–${b['gain_max']:,}`", inline=True)
        embed.add_field(name="⚠️ Risque police", value=f"`{b['risque']}%`", inline=True)
        await interaction.response.edit_message(embed=embed, view=view)


class BraquageMiniJeuView(discord.ui.View):
    def __init__(self, joueur_id, joueur_nom, guild, type_braquage, code_secret):
        super().__init__(timeout=60)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom
        self.guild = guild
        self.type_braquage = type_braquage
        self.code_secret = code_secret
        self.tentatives = 0
        self.max_tentatives = 3

    @discord.ui.button(label="🔑 Entrer le code", style=discord.ButtonStyle.primary)
    async def entrer_code(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != int(self.joueur_id):
            await interaction.response.send_message("❌ Ce n'est pas ton action.", ephemeral=True)
            return
        await interaction.response.send_modal(
            CodeBraquageModal(self.joueur_id, self.joueur_nom, self.guild, self.type_braquage, self.code_secret, self)
        )

    @discord.ui.button(label="🏃 Fuir", style=discord.ButtonStyle.grey)
    async def fuir(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.stop()
        view = ActionsView(self.joueur_id, self.joueur_nom, self.guild)
        embed = discord.Embed(title="🏃 Tu as fui !", description="Braquage annulé.", color=COLOR_ERROR)
        await interaction.response.edit_message(embed=embed, view=view)


class CodeBraquageModal(discord.ui.Modal, title="🔓 Crack du coffre"):
    code = discord.ui.TextInput(label="Code à 4 chiffres", min_length=4, max_length=4, placeholder="ex: 7392")

    def __init__(self, joueur_id, joueur_nom, guild, type_braquage, code_secret, parent_view):
        super().__init__()
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom
        self.guild = guild
        self.type_braquage = type_braquage
        self.code_secret = code_secret
        self.parent_view = parent_view

    async def on_submit(self, interaction: discord.Interaction):
        self.parent_view.tentatives += 1
        tentative = self.code.value

        if not tentative.isdigit():
            await interaction.response.send_message("❌ Le code doit être numérique.", ephemeral=True)
            return

        # Feedback type Mastermind
        feedback = []
        for i in range(4):
            if tentative[i] == self.code_secret[i]:
                feedback.append("🟢")
            elif tentative[i] in self.code_secret:
                feedback.append("🟡")
            else:
                feedback.append("🔴")
        feedback_str = " ".join(feedback)

        b = BRAQUAGES[self.type_braquage]

        if tentative == self.code_secret:
            # Succès !
            self.parent_view.stop()
            gain = random.randint(b["gain_min"], b["gain_max"])
            joueur = await db.get_joueur(self.joueur_id)
            await db.update_joueur(self.joueur_id, argent_cash=joueur["argent_cash"] + gain)
            await db.ajouter_transaction(self.joueur_id, "gain", gain, f"Braquage {b['nom']}")
            embed = discord.Embed(
                title=f"💰 {b['nom']} — RÉUSSI !",
                description=(
                    f"Code cracké en {self.parent_view.tentatives} tentative(s) !\n\n"
                    f"💵 **Gain : `${gain:,}`**"
                ),
                color=COLOR_SUCCESS
            )
            if risque_alerte(b["risque"]):
                await alerter_police(
                    interaction.guild,
                    f"🚨 **{b['nom']}** en cours — Suspects armés signalés ! Toutes unités disponibles !"
                )
                embed.add_field(name="⚠️ Alerte police !", value="La police a été alertée. Fuis !", inline=False)
            view = ActionsView(self.joueur_id, self.joueur_nom, self.guild)
            await interaction.response.edit_message(embed=embed, view=view)

        elif self.parent_view.tentatives >= self.parent_view.max_tentatives:
            # Échec
            self.parent_view.stop()
            embed = discord.Embed(
                title=f"❌ {b['nom']} — ÉCHOUÉ",
                description=f"Dernier essai : `{tentative}` → {feedback_str}\nLe coffre s'est verrouillé !",
                color=COLOR_ERROR
            )
            if risque_alerte(b["risque"] + 20):
                await alerter_police(
                    interaction.guild,
                    f"🚨 **Tentative de braquage** — {b['nom']}. Suspect en fuite !"
                )
                embed.add_field(name="🚨 Police en route !", value="Fuis immédiatement.", inline=False)
            view = ActionsView(self.joueur_id, self.joueur_nom, self.guild)
            await interaction.response.edit_message(embed=embed, view=view)

        else:
            restantes = self.parent_view.max_tentatives - self.parent_view.tentatives
            embed = discord.Embed(
                title="🔒 Code incorrect",
                description=(
                    f"Tentative `{tentative}` → {feedback_str}\n"
                    f"**{restantes} tentative(s) restante(s)**"
                ),
                color=0xFFA500
            )
            await interaction.response.edit_message(embed=embed, view=self.parent_view)


# ─────────────────────────────────────────────────────────────────────────────
#  DROGUES
# ─────────────────────────────────────────────────────────────────────────────
class DroguesView(discord.ui.View):
    def __init__(self, joueur_id, joueur_nom, guild):
        super().__init__(timeout=120)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom
        self.guild = guild

    def _embed(self):
        embed = discord.Embed(
            title="💊 Marché de la Drogue",
            description="Produis et vends. La police surveille.",
            color=COLOR_CRIME
        )
        for d_id, d in DROGUES_RECETTES.items():
            info = ITEMS_CATALOG.get(d_id, {})
            embed.add_field(
                name=f"{info.get('emoji', '💊')} {d_id.capitalize()}",
                value=(
                    f"💰 Prix vente : `${d['prix_vente']}`\n"
                    f"⚠️ Risque : {d['risque']}\n"
                    f"⏱️ Temps : {d['temps']} sec"
                ),
                inline=True
            )
        return embed

    @discord.ui.button(label="🌿 Produire Weed", style=discord.ButtonStyle.secondary, row=0)
    async def prod_weed(self, i, b): await self._produire(i, "weed")

    @discord.ui.button(label="❄️ Produire Cocaine", style=discord.ButtonStyle.secondary, row=0)
    async def prod_cocaine(self, i, b): await self._produire(i, "cocaine")

    @discord.ui.button(label="💎 Produire Meth", style=discord.ButtonStyle.secondary, row=1)
    async def prod_meth(self, i, b): await self._produire(i, "meth")

    @discord.ui.button(label="🩸 Produire Héroïne", style=discord.ButtonStyle.secondary, row=1)
    async def prod_heroine(self, i, b): await self._produire(i, "heroine")

    @discord.ui.button(label="💸 Vendre stock", style=discord.ButtonStyle.danger, row=2)
    async def vendre(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(VendreDrogueModal(self.joueur_id, self.guild))

    @discord.ui.button(label="↩️ Retour", style=discord.ButtonStyle.grey, row=2)
    async def retour(self, interaction: discord.Interaction, button: discord.ui.Button):
        view = ActionsView(self.joueur_id, self.joueur_nom, self.guild)
        await interaction.response.edit_message(embed=view._main_embed(), view=view)

    async def _produire(self, interaction: discord.Interaction, drogue: str):
        joueur = await db.get_joueur(self.joueur_id)
        if joueur["en_prison"]:
            await interaction.response.send_message("⛓️ Tu es en prison.", ephemeral=True)
            return
        recette = DROGUES_RECETTES[drogue]
        info = ITEMS_CATALOG.get(drogue, {})
        # Mini-jeu : séquence de boutons
        view = MiniJeuDrogueView(self.joueur_id, self.joueur_nom, self.guild, drogue)
        embed = discord.Embed(
            title=f"🧪 Fabrication — {drogue.capitalize()}",
            description=(
                f"Tu prépares ta production de **{drogue}**...\n\n"
                "**Mini-jeu :** Clique sur les boutons dans le bon ordre !\n"
                "L'ordre est : 🔴 → 🟡 → 🟢 → 🔵"
            ),
            color=COLOR_CRIME
        )
        embed.add_field(name="💰 Valeur", value=f"`${recette['prix_vente']}`/unité", inline=True)
        embed.add_field(name="⚠️ Risque", value=recette["risque"], inline=True)
        await interaction.response.edit_message(embed=embed, view=view)


class MiniJeuDrogueView(discord.ui.View):
    SEQUENCE = ["🔴", "🟡", "🟢", "🔵"]

    def __init__(self, joueur_id, joueur_nom, guild, drogue):
        super().__init__(timeout=30)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom
        self.guild = guild
        self.drogue = drogue
        self.progres = 0
        self.styles = [
            discord.ButtonStyle.danger,
            discord.ButtonStyle.secondary,
            discord.ButtonStyle.success,
            discord.ButtonStyle.primary
        ]
        self._update_buttons()

    def _update_buttons(self):
        self.clear_items()
        for idx, label in enumerate(self.SEQUENCE):
            btn = discord.ui.Button(
                label=label,
                style=self.styles[idx],
                custom_id=f"drogue_{idx}"
            )
            btn.callback = self._make_cb(idx)
            self.add_item(btn)

    def _make_cb(self, idx: int):
        async def callback(interaction: discord.Interaction):
            if interaction.user.id != int(self.joueur_id):
                await interaction.response.send_message("❌ Pas ton action.", ephemeral=True)
                return
            if idx == self.progres:
                self.progres += 1
                if self.progres == len(self.SEQUENCE):
                    # Succès
                    self.stop()
                    await db.ajouter_item(self.joueur_id, self.drogue, 1)
                    recette = DROGUES_RECETTES[self.drogue]
                    info = ITEMS_CATALOG.get(self.drogue, {})
                    embed = discord.Embed(
                        title=f"✅ {self.drogue.capitalize()} produite !",
                        description=f"{info.get('emoji', '💊')} **1x {self.drogue.capitalize()}** ajouté à ton inventaire.",
                        color=COLOR_SUCCESS
                    )
                    risk = {"faible": 15, "moyen": 30, "élevé": 50, "très élevé": 70}
                    if risque_alerte(risk.get(recette["risque"], 30)):
                        await alerter_police(
                            interaction.guild,
                            f"🚨 **Trafic de drogue** suspecté. Activité chimique inhabituelle détectée."
                        )
                        embed.add_field(name="⚠️", value="Alerte police ! Planque-toi.", inline=False)
                    view = ActionsView(self.joueur_id, self.joueur_nom, self.guild)
                    await interaction.response.edit_message(embed=embed, view=view)
                else:
                    progres_bar = "✅" * self.progres + "⬜" * (len(self.SEQUENCE) - self.progres)
                    await interaction.response.edit_message(
                        content=f"Progression : {progres_bar}",
                        view=self
                    )
            else:
                self.stop()
                embed = discord.Embed(
                    title="❌ Mauvais ordre !",
                    description="La production a foiré. Réessaie.",
                    color=COLOR_ERROR
                )
                if risque_alerte(35):
                    await alerter_police(interaction.guild, "🚨 Explosion suspecte signalée. Possible labo de drogue.")
                view = ActionsView(self.joueur_id, self.joueur_nom, self.guild)
                await interaction.response.edit_message(embed=embed, view=view)
        return callback


class VendreDrogueModal(discord.ui.Modal, title="💸 Vendre de la drogue"):
    drogue = discord.ui.TextInput(label="Type (weed, cocaine, meth, heroine)", max_length=10)
    quantite = discord.ui.TextInput(label="Quantité", max_length=3, default="1")

    def __init__(self, joueur_id, guild):
        super().__init__()
        self.joueur_id = joueur_id
        self.guild = guild

    async def on_submit(self, interaction: discord.Interaction):
        d_id = self.drogue.value.lower().strip()
        try:
            qty = int(self.quantite.value)
            assert qty > 0
        except (ValueError, AssertionError):
            await interaction.response.send_message("❌ Quantité invalide.", ephemeral=True)
            return

        if d_id not in DROGUES_RECETTES:
            await interaction.response.send_message(
                f"❌ Drogue inconnue. Options: {', '.join(DROGUES_RECETTES.keys())}", ephemeral=True
            )
            return

        if not await db.retirer_item(self.joueur_id, d_id, qty):
            await interaction.response.send_message("❌ Stock insuffisant.", ephemeral=True)
            return

        recette = DROGUES_RECETTES[d_id]
        gain = recette["prix_vente"] * qty
        joueur = await db.get_joueur(self.joueur_id)
        await db.update_joueur(self.joueur_id, argent_cash=joueur["argent_cash"] + gain)
        await db.ajouter_transaction(self.joueur_id, "gain", gain, f"Vente {qty}x {d_id}")

        embed = discord.Embed(
            title="💸 Vente effectuée",
            description=f"`{qty}x {d_id}` vendus pour `${gain:,}`.",
            color=COLOR_SUCCESS
        )

        risk = {"faible": 20, "moyen": 40, "élevé": 60, "très élevé": 80}
        if risque_alerte(risk.get(recette["risque"], 40)):
            await alerter_police(
                self.guild,
                f"🚨 **Transaction de drogue** signalée. Acheteur et vendeur recherchés."
            )
            embed.add_field(name="⚠️ La police est sur ta trace !", value="Sois discret.", inline=False)

        await interaction.response.send_message(embed=embed, ephemeral=True)


# ─────────────────────────────────────────────────────────────────────────────
#  FILATURE
# ─────────────────────────────────────────────────────────────────────────────
class FilatureModal(discord.ui.Modal, title="🔍 Filer un joueur"):
    cible = discord.ui.TextInput(label="ID Discord de la cible", max_length=20)
    duree = discord.ui.TextInput(label="Durée de la filature (minutes)", max_length=3, default="5")

    def __init__(self, joueur_id):
        super().__init__()
        self.joueur_id = joueur_id

    async def on_submit(self, interaction: discord.Interaction):
        cible = await db.get_joueur(self.cible.value)
        if not cible:
            await interaction.response.send_message("❌ Cible introuvable.", ephemeral=True)
            return
        # Résultat aléatoire RP
        infos = random.choice([
            f"a effectué un virement de `${random.randint(100, 5000)}`",
            "a été vu dans le quartier nord, près de l'entrepôt",
            "a rencontré un inconnu rue des Lilas",
            "est entré dans un bâtiment suspect",
            "n'a montré aucune activité particulière",
        ])
        embed = discord.Embed(
            title="🔍 Résultat de filature",
            description=f"La cible **{cible['nom']}** {infos}.",
            color=COLOR_CRIME
        )
        embed.set_footer(text="Information obtenue via filature — durée simulée")
        await interaction.response.send_message(embed=embed, ephemeral=True)


# ─────────────────────────────────────────────────────────────────────────────
#  COG
# ─────────────────────────────────────────────────────────────────────────────
class ActionsCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="actions", description="⚡ Ouvre le menu des actions criminelles")
    async def actions(self, interaction: discord.Interaction):
        joueur = await db.get_or_create_joueur(
            str(interaction.user.id), interaction.user.display_name
        )
        if joueur["en_prison"]:
            embed = discord.Embed(
                title="⛓️ Tu es en prison",
                description=f"Temps restant : **{joueur['minutes_prison']} minute(s)**\nAttends ta libération.",
                color=COLOR_ERROR
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        view = ActionsView(str(interaction.user.id), interaction.user.display_name, interaction.guild)
        await interaction.response.send_message(embed=view._main_embed(), view=view, ephemeral=True)

    @app_commands.command(name="prison", description="⛓️ Voir ton statut en prison")
    async def prison(self, interaction: discord.Interaction):
        joueur = await db.get_or_create_joueur(str(interaction.user.id), interaction.user.display_name)
        if not joueur["en_prison"]:
            await interaction.response.send_message("✅ Tu es libre !", ephemeral=True)
        else:
            embed = discord.Embed(
                title="⛓️ En prison",
                description=f"Temps restant : **{joueur['minutes_prison']} min**",
                color=COLOR_ERROR
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot):
    await bot.add_cog(ActionsCog(bot))
