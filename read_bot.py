import discord
import asyncio
import os
import requests

TOKEN = os.environ["TOKEN"]

TARGET_CHANNEL_IDS = [
    1465482115964735619,
    1466739928082677760,
]

VOICEVOX_URL = "http://127.0.0.1:50021"
SPEAKER_ID = 29

intents = discord.Intents.default()
intents.message_content = True
intents.voice_states = True
client = discord.Client(intents=intents)

READING_ENABLED = True


def create_voicevox_audio(text):
    # クエリ作成
    query = requests.post(
        f"{VOICEVOX_URL}/audio_query",
        params={"text": text, "speaker": SPEAKER_ID},
    ).json()

    # 音声合成
    audio = requests.post(
        f"{VOICEVOX_URL}/synthesis",
        params={"speaker": SPEAKER_ID},
        json=query,
    )

    with open("tts.wav", "wb") as f:
        f.write(audio.content)


async def play_tts(vc, text):
    create_voicevox_audio(text)

    while vc.is_playing():
        await asyncio.sleep(0.2)

    source = discord.FFmpegPCMAudio("tts.wav")
    vc.play(source)


async def ensure_voice(message):
    vc = discord.utils.get(client.voice_clients, guild=message.guild)

    if message.author.voice:
        channel = message.author.voice.channel
        if not vc:
            vc = await channel.connect()
        elif vc.channel != channel:
            await vc.move_to(channel)

    return vc


@client.event
async def on_message(message):
    global READING_ENABLED

    if message.author.bot:
        return

    if message.channel.id not in TARGET_CHANNEL_IDS:
        return

    if message.content.strip() == "%":
        READING_ENABLED = False
        vc = discord.utils.get(client.voice_clients, guild=message.guild)
        if vc and vc.is_playing():
            vc.stop()
        await message.channel.send("🔇 読み上げ停止")
        return

    if message.content.strip() == "%%":
        READING_ENABLED = True
        await message.channel.send("🔊 読み上げ再開")
        return

    if not READING_ENABLED:
        return

    if message.content.startswith("!"):
        return

    vc = await ensure_voice(message)
    if not vc:
        return

    await play_tts(vc, message.content)


@client.event
async def on_ready():
    print(f"Bot起動: {client.user}")


client.run(TOKEN)
