import asyncio
import json
import logging
import os
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

import discord
from discord.ext import commands

from webserver import app, keep_alive, set_discord_connected

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("discord-music-bot")

TOKEN = os.getenv("TOKEN", "").strip()
PREFIX = "."

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix=PREFIX, intents=intents, help_command=None)

def deezer_json(endpoint, params=None):
    url = "https://api.deezer.com/" + endpoint.lstrip("/")
    if params:
        url += "?" + urlencode(params)
    request = Request(url, headers={"User-Agent": "DiscordMusicBot/1.0", "Accept": "application/json"})
    with urlopen(request, timeout=15) as response:
        payload = json.load(response)
    if not isinstance(payload, dict) or "error" in payload:
        raise ValueError("O Deezer nao retornou um resultado valido.")
    return payload

def get_preview(query):
    query = query.strip()
    parsed = urlparse(query)
    if parsed.scheme in ("http", "https") and parsed.hostname and (
        parsed.hostname == "deezer.com" or parsed.hostname.endswith(".deezer.com")
    ):
        match = re.search(r"/track/(\d+)", parsed.path)
        if not match:
            raise ValueError("Use um link de faixa do Deezer (/track/ID), nao de album ou playlist.")
        track = deezer_json(f"track/{match.group(1)}")
    elif parsed.scheme in ("http", "https"):
        raise ValueError("Use o nome da musica ou um link de faixa do Deezer.")
    else:
        result = deezer_json("search", {"q": query, "limit": 5})
        tracks = result.get("data") or []
        track = next((item for item in tracks if item.get("preview")), None)
        if not track:
            raise ValueError("Nenhuma faixa com previa foi encontrada no Deezer.")

    preview = track.get("preview")
    if not preview or not preview.startswith("https://"):
        raise ValueError("Essa faixa nao possui previa disponivel no Deezer.")
    title = track.get("title", "Musica")
    artist = (track.get("artist") or {}).get("name", "Artista desconhecido")
    return preview, title, artist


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
        await ctx.send("Procurando previa no Deezer...")
        loop = asyncio.get_running_loop()
        preview_url, title, artist = await loop.run_in_executor(None, get_preview, url)

        voice = ctx.voice_client
        channel = ctx.author.voice.channel
        if voice is None:
            voice = await channel.connect(timeout=20, reconnect=True)
        elif voice.channel != channel:
            await voice.move_to(channel)
        if voice.is_playing() or voice.is_paused():
            voice.stop()

        source = discord.FFmpegOpusAudio(
            preview_url,
            before_options="-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5",
            options="-vn",
        )
        logger.info("Iniciando preview: voice_connected=%s, source_opus=%s", voice.is_connected(), source.is_opus())
        voice.play(source, after=lambda error: logger.error("Erro na previa: %s", error) if error else logger.info("Previa processada ate o fim"))
        await ctx.send(f"🎵 {artist} - {title} (previa de ate 30 segundos do Deezer)")
    except (ValueError, HTTPError, URLError) as exc:
        logger.warning("Falha na busca do Deezer: %s", exc)
        await ctx.send(f"Nao foi possivel tocar a previa: {exc}")
    except Exception as exc:
        logger.exception("Falha de reproducao")
        await ctx.send(f"Falha ao reproduzir: {type(exc).__name__}. Veja os logs do Render.")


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
        await ctx.send("Previa interrompida. Nao ha fila de reproducao.")
    else:
        await ctx.send("Nenhuma previa esta tocando.")



@bot.command(name="teste")
async def teste(ctx):
    """Toca um tom sintetizado de 3 segundos para diagnosticar a saida de voz."""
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
        source = discord.FFmpegOpusAudio(
            "sine=frequency=440:duration=5",
            before_options="-f lavfi",
            options="-vn",
            bitrate=96,
        )
        logger.info("Iniciando teste Opus: voice_connected=%s source_opus=%s", voice.is_connected(), source.is_opus())
        voice.play(source, after=lambda error: logger.error("Falha no teste de audio: %s", error) if error else logger.info("Teste de audio Opus finalizado"))
        await ctx.send("🔊 Teste de audio: tom de 5 segundos. Se nao ouvir, confira o volume do bot e as permissoes de voz no Discord.")
    except Exception as exc:
        logger.exception("Falha no teste de voz")
        await ctx.send(f"Falha no teste de voz: {type(exc).__name__}. Confira os logs do Render.")


@bot.command(name="vozstatus")
async def vozstatus(ctx):
    """Mostra permissoes e estado de voz para diagnosticar audio mudo."""
    member = ctx.guild.me if ctx.guild else None
    channel = ctx.voice_client.channel if ctx.voice_client else None
    if not member or not channel:
        await ctx.send("O bot nao esta conectado a um canal de voz deste servidor.")
        return
    permissions = channel.permissions_for(member)
    state = member.voice
    voice = ctx.voice_client
    details = (
        f"Canal: {channel.name} | "
        f"Conectado: {voice.is_connected()} | Tocando: {voice.is_playing()} | "
        f"Pode conectar: {permissions.connect} | Pode falar: {permissions.speak} | "
        f"Silenciado pelo servidor: {bool(state.mute) if state else 'desconhecido'} | "
        f"Suprimido (palco): {bool(state.suppress) if state else 'desconhecido'}"
    )
    logger.info("Diagnostico de voz: %s", details)
    await ctx.send(details)

@bot.command(name="ajuda")
async def ajuda(ctx):
    await ctx.send("Comandos: .play <nome ou link de faixa Deezer> (previa de ate 30s), .stop, .skip, .ajuda")


if __name__ == "__main__":
    if not TOKEN:
        logger.warning("TOKEN nao configurado. Adicione TOKEN em Environment no Render.")
        app.run(host="0.0.0.0", port=int(os.getenv("PORT", "10000")))
    else:
        keep_alive()
        bot.run(TOKEN, log_handler=None)
