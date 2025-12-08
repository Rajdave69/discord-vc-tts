import discord
from fastapi import FastAPI, HTTPException
import threading
import uvicorn
from gtts import gTTS
from pydantic import BaseModel

DISCORD_TOKEN = ''
GUILD_ID = 123

# the API part
app = FastAPI()

@app.get("/ping")
async def ping():
    return {"message": "pong from FastAPI"}

class MessagePayload(BaseModel):
    text: str

@app.get("/join/{channel_id}")
async def join_channel(channel_id: int):
    if not bot.is_ready():
        raise HTTPException(status_code=503, detail="Bot not ready yet")

    vc = await ensure_join_voice(channel_id)
    return {"status": "joined", "channel_id": vc.channel.id}


@app.post("/message")
async def tts_message(payload: MessagePayload):
    if not bot.is_ready():
        raise HTTPException(status_code=503, detail="Bot not ready yet")

    if not bot.voice_clients:
        raise HTTPException(status_code=400, detail="Bot is not connected to a voice channel")

    text = payload.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Text cannot be empty")

    # For simplicity, use the first voice client (single-guild assumption)
    vc: discord.VoiceClient = bot.voice_clients[0]

    # Generate TTS file
    tts_filename = "tts_output.mp3"
    tts = gTTS(text=text, lang="en")
    tts.save(tts_filename)

    # Stop any currently playing audio
    if vc.is_playing():
        vc.stop()

    # Play the generated audio
    audio_source = discord.FFmpegPCMAudio(tts_filename)
    vc.play(audio_source)

    return {"status": "playing", "channel_id": vc.channel.id, "text": text}

def run_api():
    # Runs FastAPI with uvicorn in this thread
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")



# The bot part
bot = discord.Client(intents=discord.Intents.all())
@bot.event
async def on_ready():
    print('We have logged in as {0.user}'.format(bot))


async def ensure_join_voice(channel_id: int) -> discord.VoiceClient:
    """Join the given voice channel, or move there if already connected."""
    channel = bot.get_channel(channel_id)

    if channel is None:
        raise HTTPException(status_code=404, detail="Channel not found")

    if not isinstance(channel, discord.VoiceChannel):
        raise HTTPException(status_code=400, detail="Channel is not a voice channel")

    # Already connected somewhere?
    # (Simple: assume single guild / single connection)
    if bot.voice_clients:
        vc = bot.voice_clients[0]
        if vc.channel.id == channel_id:
            return vc  # already in the right channel
        await vc.move_to(channel)
        return vc

    # Not connected yet → connect
    vc = await channel.connect()
    return vc



if __name__ == "__main__":
    # Start FastAPI server in the background
    api_thread = threading.Thread(target=run_api, daemon=True)
    api_thread.start()

    # Start Discord bot (blocks until bot shuts down)
    bot.run(DISCORD_TOKEN)