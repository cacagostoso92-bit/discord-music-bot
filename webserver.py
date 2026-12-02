import os
from threading import Thread

from flask import Flask, jsonify

app = Flask(__name__)
discord_connected = False


def set_discord_connected(connected: bool):
    global discord_connected
    discord_connected = connected


@app.get("/")
def home():
    return jsonify(
        service="discord-music-bot",
        discord_connected=discord_connected,
        token_configured=bool(os.getenv("TOKEN", "").strip()),
    )


def keep_alive():
    thread = Thread(
        target=lambda: app.run(
            host="0.0.0.0",
            port=int(os.getenv("PORT", "10000")),
            use_reloader=False,
        ),
        daemon=True,
    )
    thread.start()
