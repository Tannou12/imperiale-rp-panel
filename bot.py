"""
Imperiale RP — Bot Principal
discord.py 2.x  |  Slash Commands  |  SQLite
"""
import discord
from discord.ext import commands
import asyncio
import os
import logging

from config import TOKEN
from database import init_db

# ── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
log = logging.getLogger("ImperialeRP")

# ── Intents ───────────────────────────────────────────────────────────────────
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

# ── Bot ───────────────────────────────────────────────────────────────────────
class ImperialeBot(commands.Bot):
    def __init__(self):
        super().__init__(
            command_prefix="!",
            intents=intents,
            help_command=None
        )

    async def setup_hook(self):
        # Init base de données
        os.makedirs("data", exist_ok=True)
        await init_db()
        log.info("Base de données initialisée.")

        # Chargement des cogs
        cogs = ["telephone", "inventaire", "metier", "actions", "garage", "maison", "gang", "profil"]
        for cog in cogs:
            try:
                await self.load_extension(f"cogs.{cog}")
                log.info(f"Cog chargé : {cog}")
            except Exception as e:
                log.error(f"Erreur chargement cog {cog}: {e}")

        # Sync des slash commands (global)
        synced = await self.tree.sync()
        log.info(f"{len(synced)} slash command(s) synchronisée(s).")

    async def on_ready(self):
        log.info(f"Connecté en tant que {self.user} (ID: {self.user.id})")
        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.playing,
                name="Imperiale RP 🏙️"
            )
        )

    async def on_command_error(self, ctx, error):
        if isinstance(error, commands.CommandNotFound):
            return
        log.error(f"Erreur commande: {error}")


bot = ImperialeBot()

# ── Commande admin : rechargement à chaud ────────────────────────────────────
@bot.command(name="reload")
@commands.is_owner()
async def reload_cog(ctx, cog: str):
    try:
        await bot.reload_extension(f"cogs.{cog}")
        await ctx.send(f"✅ Cog `{cog}` rechargé.")
    except Exception as e:
        await ctx.send(f"❌ Erreur : {e}")


@bot.command(name="sync")
@commands.is_owner()
async def sync_commands(ctx):
    synced = await bot.tree.sync()
    await ctx.send(f"✅ {len(synced)} commande(s) synchronisée(s).")


if __name__ == "__main__":
    bot.run(TOKEN, log_handler=None)
