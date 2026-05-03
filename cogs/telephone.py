"""
Imperiale RP — Cog /telephone
Smartphone RP complet : SMS, Wallet, Crypto, Instagram RP, DarkChat, verrouillage PIN
"""
import discord
from discord import app_commands
from discord.ext import commands
import random
import string

import database as db
from config import COLOR_PHONE, COLOR_SUCCESS, COLOR_ERROR, COLOR_GOLD


# ─────────────────────────────────────────────────────────────────────────────
#  VUE PRINCIPALE — Écran d'accueil du téléphone
# ─────────────────────────────────────────────────────────────────────────────
class TelephoneView(discord.ui.View):
    def __init__(self, joueur_id: str, joueur_nom: str):
        super().__init__(timeout=120)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom

    def _home_embed(self):
        embed = discord.Embed(
            title="📱 Smartphone RP — Imperiale",
            description=(
                "```\n"
                "┌─────────────────────────┐\n"
                "│  📶 IMPERIALE  🔋 100%  │\n"
                "├─────────────────────────┤\n"
                "│                         │\n"
                "│   Sélectionne une app   │\n"
                "│                         │\n"
                "└─────────────────────────┘\n"
                "```"
            ),
            color=COLOR_PHONE
        )
        embed.set_footer(text=f"📱 {self.joueur_nom}")
        return embed

    @discord.ui.button(label="💬 SMS", style=discord.ButtonStyle.secondary, row=0)
    async def btn_sms(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(
            embed=await build_sms_embed(self.joueur_id),
            view=SMSView(self.joueur_id, self.joueur_nom)
        )

    @discord.ui.button(label="💰 Wallet", style=discord.ButtonStyle.secondary, row=0)
    async def btn_wallet(self, interaction: discord.Interaction, button: discord.ui.Button):
        joueur = await db.get_joueur(self.joueur_id)
        embed = build_wallet_embed(joueur)
        await interaction.response.edit_message(embed=embed, view=WalletView(self.joueur_id, self.joueur_nom))

    @discord.ui.button(label="₿ Crypto", style=discord.ButtonStyle.secondary, row=0)
    async def btn_crypto(self, interaction: discord.Interaction, button: discord.ui.Button):
        joueur = await db.get_joueur(self.joueur_id)
        embed = build_crypto_embed(joueur)
        await interaction.response.edit_message(embed=embed, view=CryptoView(self.joueur_id, self.joueur_nom))

    @discord.ui.button(label="📸 Instagram", style=discord.ButtonStyle.secondary, row=1)
    async def btn_instagram(self, interaction: discord.Interaction, button: discord.ui.Button):
        posts = await db.get_feed_instagram(limit=5)
        embed = build_instagram_embed(posts)
        await interaction.response.edit_message(embed=embed, view=InstagramView(self.joueur_id, self.joueur_nom))

    @discord.ui.button(label="🌑 DarkChat", style=discord.ButtonStyle.danger, row=1)
    async def btn_darkchat(self, interaction: discord.Interaction, button: discord.ui.Button):
        msgs = await db.get_darkchat(limit=8)
        embed = build_darkchat_embed(msgs)
        await interaction.response.edit_message(embed=embed, view=DarkChatView(self.joueur_id, self.joueur_nom))

    @discord.ui.button(label="🔒 PIN", style=discord.ButtonStyle.grey, row=1)
    async def btn_pin(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(PINModal(self.joueur_id, self.joueur_nom))


# ─────────────────────────────────────────────────────────────────────────────
#  SMS
# ─────────────────────────────────────────────────────────────────────────────
async def build_sms_embed(joueur_id: str):
    recus = await db.get_sms_recus(joueur_id, limit=5)
    embed = discord.Embed(title="💬 SMS — Messages reçus", color=COLOR_PHONE)
    if not recus:
        embed.description = "*Aucun message.*"
    else:
        for sms in recus:
            lu = "✅" if sms["lu"] else "🔵"
            embed.add_field(
                name=f"{lu} De: `{sms['de'][:20]}` — {sms['created_at'][:16]}",
                value=f"> {sms['message'][:100]}",
                inline=False
            )
    return embed


class SMSView(discord.ui.View):
    def __init__(self, joueur_id, joueur_nom):
        super().__init__(timeout=120)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom

    @discord.ui.button(label="✉️ Envoyer SMS", style=discord.ButtonStyle.primary)
    async def envoyer(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(EnvoiSMSModal(self.joueur_id))

    @discord.ui.button(label="📤 Envoyés", style=discord.ButtonStyle.secondary)
    async def envoyes(self, interaction: discord.Interaction, button: discord.ui.Button):
        msgs = await db.get_sms_envoyes(self.joueur_id, limit=5)
        embed = discord.Embed(title="📤 SMS envoyés", color=COLOR_PHONE)
        if not msgs:
            embed.description = "*Aucun message envoyé.*"
        else:
            for sms in msgs:
                embed.add_field(
                    name=f"À: `{sms['a'][:20]}` — {sms['created_at'][:16]}",
                    value=f"> {sms['message'][:100]}",
                    inline=False
                )
        await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(label="🏠 Accueil", style=discord.ButtonStyle.grey)
    async def accueil(self, interaction: discord.Interaction, button: discord.ui.Button):
        view = TelephoneView(self.joueur_id, self.joueur_nom)
        await interaction.response.edit_message(embed=view._home_embed(), view=view)


class EnvoiSMSModal(discord.ui.Modal, title="💬 Envoyer un SMS"):
    destinataire = discord.ui.TextInput(
        label="ID Discord du destinataire",
        placeholder="ex: 123456789012345678",
        max_length=20
    )
    message = discord.ui.TextInput(
        label="Message",
        style=discord.TextStyle.paragraph,
        max_length=200
    )

    def __init__(self, joueur_id: str):
        super().__init__()
        self.joueur_id = joueur_id

    async def on_submit(self, interaction: discord.Interaction):
        dest = self.destinataire.value.strip()
        msg = self.message.value.strip()
        dest_joueur = await db.get_joueur(dest)
        if not dest_joueur:
            await interaction.response.send_message(
                "❌ Ce joueur n'existe pas.", ephemeral=True
            )
            return
        await db.envoyer_sms(self.joueur_id, dest, msg)
        await interaction.response.send_message(
            f"✅ SMS envoyé à `{dest_joueur['nom']}`.", ephemeral=True
        )


# ─────────────────────────────────────────────────────────────────────────────
#  WALLET
# ─────────────────────────────────────────────────────────────────────────────
def build_wallet_embed(joueur):
    embed = discord.Embed(title="💰 Wallet — Finances", color=COLOR_GOLD)
    embed.add_field(name="💵 Cash", value=f"`${joueur['argent_cash']:,}`", inline=True)
    embed.add_field(name="🏦 Banque", value=f"`${joueur['argent_banque']:,}`", inline=True)
    embed.add_field(name="💎 Total", value=f"`${joueur['argent_cash'] + joueur['argent_banque']:,}`", inline=True)
    return embed


class WalletView(discord.ui.View):
    def __init__(self, joueur_id, joueur_nom):
        super().__init__(timeout=120)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom

    @discord.ui.button(label="🏦 Déposer", style=discord.ButtonStyle.primary)
    async def deposer(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(TransactionModal(self.joueur_id, "depot"))

    @discord.ui.button(label="💸 Retirer", style=discord.ButtonStyle.secondary)
    async def retirer(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(TransactionModal(self.joueur_id, "retrait"))

    @discord.ui.button(label="📜 Historique", style=discord.ButtonStyle.grey)
    async def historique(self, interaction: discord.Interaction, button: discord.ui.Button):
        txs = await db.get_transactions(self.joueur_id, limit=8)
        embed = discord.Embed(title="📜 Historique transactions", color=COLOR_GOLD)
        if not txs:
            embed.description = "*Aucune transaction.*"
        else:
            for tx in txs:
                signe = "+" if tx["type"] in ("depot", "salaire", "gain") else "-"
                embed.add_field(
                    name=f"{signe}${tx['montant']:,} — {tx['type']} ({tx['created_at'][:10]})",
                    value=f"> {tx['description'] or 'N/A'}",
                    inline=False
                )
        await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(label="🏠 Accueil", style=discord.ButtonStyle.grey)
    async def accueil(self, interaction: discord.Interaction, button: discord.ui.Button):
        view = TelephoneView(self.joueur_id, self.joueur_nom)
        await interaction.response.edit_message(embed=view._home_embed(), view=view)


class TransactionModal(discord.ui.Modal):
    montant_input = discord.ui.TextInput(label="Montant ($)", placeholder="ex: 500", max_length=10)

    def __init__(self, joueur_id: str, type_: str):
        super().__init__(title="🏦 Dépôt bancaire" if type_ == "depot" else "💸 Retrait bancaire")
        self.joueur_id = joueur_id
        self.type_ = type_

    async def on_submit(self, interaction: discord.Interaction):
        try:
            montant = int(self.montant_input.value)
            assert montant > 0
        except (ValueError, AssertionError):
            await interaction.response.send_message("❌ Montant invalide.", ephemeral=True)
            return

        joueur = await db.get_joueur(self.joueur_id)
        if self.type_ == "depot":
            if joueur["argent_cash"] < montant:
                await interaction.response.send_message("❌ Cash insuffisant.", ephemeral=True)
                return
            await db.update_joueur(
                self.joueur_id,
                argent_cash=joueur["argent_cash"] - montant,
                argent_banque=joueur["argent_banque"] + montant
            )
            await db.ajouter_transaction(self.joueur_id, "depot", montant, "Dépôt en banque")
            await interaction.response.send_message(f"✅ `${montant:,}` déposé.", ephemeral=True)
        else:
            if joueur["argent_banque"] < montant:
                await interaction.response.send_message("❌ Solde bancaire insuffisant.", ephemeral=True)
                return
            await db.update_joueur(
                self.joueur_id,
                argent_cash=joueur["argent_cash"] + montant,
                argent_banque=joueur["argent_banque"] - montant
            )
            await db.ajouter_transaction(self.joueur_id, "retrait", montant, "Retrait en banque")
            await interaction.response.send_message(f"✅ `${montant:,}` retiré.", ephemeral=True)


# ─────────────────────────────────────────────────────────────────────────────
#  CRYPTO
# ─────────────────────────────────────────────────────────────────────────────
BTC_PRICE_BASE = 35000  # Prix simulé

def build_crypto_embed(joueur):
    variation = random.uniform(-5, 5)
    btc_price = int(BTC_PRICE_BASE * (1 + variation / 100))
    valeur = round(joueur["crypto_btc"] * btc_price, 2)
    trend = "📈" if variation > 0 else "📉"
    embed = discord.Embed(title="₿ Crypto Wallet", color=0xF7931A)
    embed.add_field(name="₿ Bitcoin possédé", value=f"`{joueur['crypto_btc']:.4f} BTC`", inline=True)
    embed.add_field(name="💲 Prix actuel", value=f"`${btc_price:,}`  {trend} {variation:+.1f}%", inline=True)
    embed.add_field(name="💎 Valeur", value=f"`${valeur:,.2f}`", inline=True)
    embed.set_footer(text="⚠️ Prix simulé — varie à chaque consultation")
    return embed


class CryptoView(discord.ui.View):
    def __init__(self, joueur_id, joueur_nom):
        super().__init__(timeout=120)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom

    @discord.ui.button(label="💸 Vendre BTC", style=discord.ButtonStyle.danger)
    async def vendre(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(CryptoVenteModal(self.joueur_id))

    @discord.ui.button(label="🏠 Accueil", style=discord.ButtonStyle.grey)
    async def accueil(self, interaction: discord.Interaction, button: discord.ui.Button):
        view = TelephoneView(self.joueur_id, self.joueur_nom)
        await interaction.response.edit_message(embed=view._home_embed(), view=view)


class CryptoVenteModal(discord.ui.Modal, title="₿ Vendre du Bitcoin"):
    quantite = discord.ui.TextInput(label="Quantité BTC à vendre", placeholder="ex: 0.5", max_length=10)

    def __init__(self, joueur_id):
        super().__init__()
        self.joueur_id = joueur_id

    async def on_submit(self, interaction: discord.Interaction):
        try:
            qty = float(self.quantite.value)
            assert qty > 0
        except (ValueError, AssertionError):
            await interaction.response.send_message("❌ Quantité invalide.", ephemeral=True)
            return
        joueur = await db.get_joueur(self.joueur_id)
        if joueur["crypto_btc"] < qty:
            await interaction.response.send_message("❌ BTC insuffisant.", ephemeral=True)
            return
        variation = random.uniform(-5, 5)
        btc_price = int(BTC_PRICE_BASE * (1 + variation / 100))
        gain = int(qty * btc_price)
        await db.update_joueur(
            self.joueur_id,
            crypto_btc=round(joueur["crypto_btc"] - qty, 4),
            argent_cash=joueur["argent_cash"] + gain
        )
        await db.ajouter_transaction(self.joueur_id, "gain", gain, f"Vente {qty} BTC à ${btc_price}")
        await interaction.response.send_message(
            f"✅ Vendu `{qty} BTC` pour `${gain:,}`.", ephemeral=True
        )


# ─────────────────────────────────────────────────────────────────────────────
#  INSTAGRAM RP
# ─────────────────────────────────────────────────────────────────────────────
def build_instagram_embed(posts):
    embed = discord.Embed(title="📸 Instagram RP — Feed", color=0xE1306C)
    if not posts:
        embed.description = "*Aucun post pour l'instant. Sois le premier !*"
    else:
        for post in posts:
            embed.add_field(
                name=f"👤 `{post['auteur_id'][:10]}...` · ❤️ {post['likes']} · {post['created_at'][:10]}",
                value=f"> {post['contenu'][:150]}",
                inline=False
            )
    return embed


class InstagramView(discord.ui.View):
    def __init__(self, joueur_id, joueur_nom):
        super().__init__(timeout=120)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom

    @discord.ui.button(label="📝 Poster", style=discord.ButtonStyle.primary)
    async def poster(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(InstagramPostModal(self.joueur_id))

    @discord.ui.button(label="🏠 Accueil", style=discord.ButtonStyle.grey)
    async def accueil(self, interaction: discord.Interaction, button: discord.ui.Button):
        view = TelephoneView(self.joueur_id, self.joueur_nom)
        await interaction.response.edit_message(embed=view._home_embed(), view=view)


class InstagramPostModal(discord.ui.Modal, title="📸 Nouveau post Instagram"):
    contenu = discord.ui.TextInput(
        label="Ton post",
        style=discord.TextStyle.paragraph,
        max_length=280,
        placeholder="Partage un moment de ta vie RP..."
    )

    def __init__(self, joueur_id):
        super().__init__()
        self.joueur_id = joueur_id

    async def on_submit(self, interaction: discord.Interaction):
        await db.poster_instagram(self.joueur_id, self.contenu.value)
        await interaction.response.send_message("✅ Post publié sur Instagram RP !", ephemeral=True)


# ─────────────────────────────────────────────────────────────────────────────
#  DARKCHAT
# ─────────────────────────────────────────────────────────────────────────────
def build_darkchat_embed(msgs):
    embed = discord.Embed(
        title="🌑 DarkChat — Réseau Anonyme",
        description="*Messages chiffrés. Aucune traçabilité.*",
        color=0x1A1A2E
    )
    if not msgs:
        embed.add_field(name="Silence radio...", value="*Le DarkChat est vide.*", inline=False)
    else:
        for msg in msgs:
            embed.add_field(
                name=f"👤 `{msg['pseudo_anon']}` — {msg['created_at'][11:16]}",
                value=f"> {msg['message'][:120]}",
                inline=False
            )
    embed.set_footer(text="⚠️ Activité illégale surveillée par la police")
    return embed


class DarkChatView(discord.ui.View):
    def __init__(self, joueur_id, joueur_nom):
        super().__init__(timeout=120)
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom

    @discord.ui.button(label="💬 Envoyer message", style=discord.ButtonStyle.danger)
    async def envoyer(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(DarkChatModal(self.joueur_id))

    @discord.ui.button(label="🏠 Accueil", style=discord.ButtonStyle.grey)
    async def accueil(self, interaction: discord.Interaction, button: discord.ui.Button):
        view = TelephoneView(self.joueur_id, self.joueur_nom)
        await interaction.response.edit_message(embed=view._home_embed(), view=view)


class DarkChatModal(discord.ui.Modal, title="🌑 DarkChat — Message anonyme"):
    pseudo = discord.ui.TextInput(label="Pseudo anonyme", max_length=20, placeholder="ex: Shadow_47")
    message = discord.ui.TextInput(
        label="Message",
        style=discord.TextStyle.paragraph,
        max_length=200
    )

    def __init__(self, joueur_id):
        super().__init__()
        self.joueur_id = joueur_id

    async def on_submit(self, interaction: discord.Interaction):
        await db.poster_darkchat(self.joueur_id, self.pseudo.value, self.message.value)
        await interaction.response.send_message("✅ Message envoyé sur DarkChat.", ephemeral=True)


# ─────────────────────────────────────────────────────────────────────────────
#  PIN — Verrouillage téléphone
# ─────────────────────────────────────────────────────────────────────────────
class PINModal(discord.ui.Modal, title="🔒 Définir / Changer le PIN"):
    pin = discord.ui.TextInput(
        label="Nouveau PIN (4 chiffres)",
        min_length=4, max_length=4,
        placeholder="ex: 1234"
    )

    def __init__(self, joueur_id, joueur_nom):
        super().__init__()
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom

    async def on_submit(self, interaction: discord.Interaction):
        if not self.pin.value.isdigit():
            await interaction.response.send_message("❌ Le PIN doit contenir uniquement des chiffres.", ephemeral=True)
            return
        await db.update_joueur(self.joueur_id, pin_telephone=self.pin.value)
        await interaction.response.send_message(
            f"✅ PIN défini. Ton téléphone est sécurisé 🔒", ephemeral=True
        )


# ─────────────────────────────────────────────────────────────────────────────
#  COG
# ─────────────────────────────────────────────────────────────────────────────
class TelephoneCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="telephone", description="📱 Ouvre ton smartphone RP")
    async def telephone(self, interaction: discord.Interaction):
        joueur = await db.get_or_create_joueur(
            str(interaction.user.id),
            interaction.user.display_name
        )

        # Vérif PIN si verrouillé
        if joueur["telephone_verrouille"] and joueur["pin_telephone"]:
            await interaction.response.send_modal(
                UnlockPINModal(str(interaction.user.id), interaction.user.display_name)
            )
            return

        view = TelephoneView(str(interaction.user.id), interaction.user.display_name)
        await interaction.response.send_message(embed=view._home_embed(), view=view, ephemeral=True)

    @app_commands.command(name="virer", description="💸 Virer de l'argent à un joueur")
    @app_commands.describe(joueur="@Joueur à qui virer", montant="Montant à envoyer")
    async def virer(self, interaction: discord.Interaction, joueur: discord.Member, montant: int):
        if montant <= 0:
            await interaction.response.send_message("❌ Montant invalide.", ephemeral=True)
            return
        if joueur.id == interaction.user.id:
            await interaction.response.send_message("❌ Tu ne peux pas te virer à toi-même.", ephemeral=True)
            return

        sender = await db.get_or_create_joueur(str(interaction.user.id), interaction.user.display_name)
        receiver = await db.get_or_create_joueur(str(joueur.id), joueur.display_name)

        if sender["argent_cash"] < montant:
            await interaction.response.send_message("❌ Cash insuffisant.", ephemeral=True)
            return

        await db.update_joueur(str(interaction.user.id), argent_cash=sender["argent_cash"] - montant)
        await db.update_joueur(str(joueur.id), argent_cash=receiver["argent_cash"] + montant)
        await db.ajouter_transaction(str(interaction.user.id), "virement", montant, f"Virement vers {joueur.display_name}")
        await db.ajouter_transaction(str(joueur.id), "reception", montant, f"Virement de {interaction.user.display_name}")

        embed = discord.Embed(
            title="💸 Virement effectué",
            description=f"**{interaction.user.display_name}** → **{joueur.display_name}**\nMontant : `${montant:,}`",
            color=COLOR_SUCCESS
        )
        await interaction.response.send_message(embed=embed)


class UnlockPINModal(discord.ui.Modal, title="🔒 Déverrouiller le téléphone"):
    pin = discord.ui.TextInput(label="Entrer le PIN", min_length=4, max_length=4)

    def __init__(self, joueur_id, joueur_nom):
        super().__init__()
        self.joueur_id = joueur_id
        self.joueur_nom = joueur_nom

    async def on_submit(self, interaction: discord.Interaction):
        joueur = await db.get_joueur(self.joueur_id)
        if self.pin.value != joueur["pin_telephone"]:
            await interaction.response.send_message("❌ PIN incorrect.", ephemeral=True)
            return
        view = TelephoneView(self.joueur_id, self.joueur_nom)
        await interaction.response.send_message(embed=view._home_embed(), view=view, ephemeral=True)


async def setup(bot):
    await bot.add_cog(TelephoneCog(bot))
