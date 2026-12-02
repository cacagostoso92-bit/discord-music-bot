import asyncio
import logging
import os

import discord
import yt_dlp
from discord.ext import commands

from webserver import app, keep_alive, set_discord_connected

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("discord-music-bot")

TOKEN = os.getenv("TOKEN", "").strip()
PREFIX = "."

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix=PREFIX, intents=intents, help_command=None)

YDL_OPTIONS = {
    "format": "bestaudio/best",
    "noplaylist": True,
    "quiet": True,
    "no_warnings": True,
    "default_search": "ytsearch1",
    "extract_flat": False,
}


def get_audio_url(query):
    # A plain name should retrieve only one search result, never a full playlist.
    if not query.startswith(("https://", "http://", "ytsearch:")):
        query = "ytsearch1:" + query
    with yt_dlp.YoutubeDL(YDL_OPTIONS) as ydl:
        info = ydl.extract_info(query, download=False)
        if "entries" in info:
            info = next((entry for entry in info["entries"] if entry), None)
        if not info or not info.get("url"):
            raise ValueError("Nao foi possivel encontrar um stream de audio.")
        return info["url"], info.get("title", query)


@bot.event
async def on_ready():
    set_discord_connected(True)
    logger.info("Bot conectado como %s (%s)", bot.user, bot.user.id)


@bot.event
async def on_disconnect():
    set_discord_connected(False)


@bot.command()
async def play(ctx, *, url: str):
    if not ctx.author.voice or not ctx.author.voice.channel:
        await ctx.send("Entre em um canal de voz primeiro.")
        return

    try:
        voice = ctx.voice_client
        channel = ctx.author.voice.channel
        if voice is None:
            voice = await channel.connect(timeout=20, reconnect=True)
        elif voice.channel != channel:
            await voice.move_to(channel)

        if voice.is_playing() or voice.is_paused():
            voice.stop()

        await ctx.send("Procurando o audio...")
        loop = asyncio.get_running_loop()
        audio_url, title = await loop.run_in_executor(None, get_audio_url, url)
        source = discord.FFmpegPCMAudio(
            audio_url,
            before_options="-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5",
            options="-vn",
        )
        voice.play(source, after=lambda error: logger.error("Erro no player: %s", error) if error else None)
        await ctx.send(f"Tocando agora: {title}")
    except Exception as exc:
        logger.exception("Falha ao reproduzir audio")
        message = str(exc).lower()
        if "sign in to confirm" in message or "not a bot" in message:
            await ctx.send(
                "O YouTube exigiu verificacao anti-bot para o IP do Render. "
                "Nao e erro do Discord. Tente novamente mais tarde ou use outra fonte de audio autorizada."
            )
        elif isinstance(exc, yt_dlp.utils.DownloadError):
            await ctx.send("A fonte de audio recusou o acesso ou nao esta disponivel. Tente outro link.")
        else:
            await ctx.send(f"Nao foi possivel reproduzir: {type(exc).__name__}. Confira os logs do Render.")


@bot.command()
async def stop(ctx):
    voice = ctx.voice_client
    if not voice:
        await ctx.send("O bot nao esta em um canal de voz.")
        return
    if voice.is_playing() or voice.is_paused():
        voice.stop()
    await voice.disconnect()
    await ctx.send("Reproducao encerrada.")


@bot.command()
async def skip(ctx):
    voice = ctx.voice_client
    if voice and (voice.is_playing() or voice.is_paused()):
        voice.stop()
        await ctx.send("Musica interrompida. Este bot nao tem fila de reproducao.")
    else:
        await ctx.send("Nenhuma musica esta tocando.")


@bot.command(name="ajuda")
async def ajuda(ctx):
    await ctx.send("Comandos: .play <link do YouTube>, .stop, .skip, .ajuda")


if __name__ == "__main__":
    if not TOKEN:
        logger.warning("TOKEN nao configurado. Adicione TOKEN em Environment no Render.")
        app.run(host="0.0.0.0", port=int(os.getenv("PORT", "10000")))
    else:
        keep_alive()
        bot.run(TOKEN, log_handler=None)
