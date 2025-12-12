import discord
from fastapi import FastAPI
from fastapi.responses import JSONResponse
import threading
import uvicorn
import asyncio
from gtts import gTTS
from pydantic import BaseModel

DISCORD_TOKEN = ''
GUILD_ID = 123
USER_ID = 123

tts_filename = "tts_output.mp3"

# the API part
app = FastAPI()

# The bot part - with proper intents for voice
intents = discord.Intents.default()
intents.message_content = True
intents.voice_states = True
intents.guilds = True
intents.members = True

bot = discord.Client(intents=intents)

# Store the bot's event loop reference
bot_loop: asyncio.AbstractEventLoop = None


def run_in_bot_loop(coro):
    """Run a coroutine in the bot's event loop from another thread."""
    if bot_loop is None:
        raise Exception("Bot event loop not initialized")
    future = asyncio.run_coroutine_threadsafe(coro, bot_loop)
    return future.result(timeout=30)  # Wait up to 30 seconds


class MessageRequest(BaseModel):
    text: str


@app.get("/ping")
async def ping():
    return {"message": "pong from FastAPI"}


@app.post("/join")
def join_voice():
    """Join the voice channel that the user is connected to"""
    try:
        if not bot.is_ready():
            return JSONResponse({"error": "Bot not ready yet"}, status_code=503)

        # Find the guild
        guild = bot.get_guild(GUILD_ID)
        if guild is None:
            return JSONResponse({"error": "Guild not found"}, status_code=404)

        # Find the user
        member = guild.get_member(USER_ID)
        if member is None:
            return JSONResponse({"error": "User not found in guild"}, status_code=404)

        # Check if user is in a voice channel
        if member.voice is None or member.voice.channel is None:
            return JSONResponse({"error": "User is not connected to a voice channel"}, status_code=400)

        channel_id = member.voice.channel.id
        vc = run_in_bot_loop(ensure_join_voice(channel_id))
        return {"channel_id": vc.channel.id}
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/leave")
def leave_voice():
    """Leave the current voice channel"""
    try:
        if not bot.is_ready():
            return JSONResponse({"error": "Bot not ready yet"}, status_code=503)

        if not bot.voice_clients:
            return JSONResponse({"error": "Bot is not connected to a voice channel"}, status_code=400)

        # Disconnect from voice
        vc: discord.VoiceClient = bot.voice_clients[0]
        channel_id = vc.channel.id
        run_in_bot_loop(vc.disconnect(force=True))
        return {"channel_id": channel_id}
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/message")
def send_tts_message(request: MessageRequest):
    """Send a TTS message to the voice channel"""
    try:
        text = request.text.strip()
        if not text:
            return JSONResponse({"error": "Text cannot be empty"}, status_code=400)

        if not bot.is_ready():
            return JSONResponse({"error": "Bot not ready yet"}, status_code=503)

        if not bot.voice_clients:
            return JSONResponse({"error": "Bot is not connected to a voice channel"}, status_code=400)

        # For simplicity, use the first voice client (single-guild assumption)
        vc: discord.VoiceClient = bot.voice_clients[0]

        # Check if voice client is still connected
        if not vc.is_connected():
            return JSONResponse({"error": "Voice client is not connected"}, status_code=400)

        tts = gTTS(text=text, lang="en", tld="co.uk", slow=False)
        tts.save(tts_filename)

        # Stop any currently playing audio
        if vc.is_playing():
            vc.stop()

        # Play the generated audio (this is thread-safe in discord.py)
        audio_source = discord.FFmpegPCMAudio(tts_filename)
        vc.play(audio_source)

        return {"message": "Playing TTS audio"}
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


async def ensure_join_voice(channel_id: int) -> discord.VoiceClient:
    """Join the given voice channel, or move there if already connected."""
    channel = bot.get_channel(channel_id)

    if channel is None:
        raise Exception("Channel not found")

    if not isinstance(channel, discord.VoiceChannel):
        raise Exception("Channel is not a voice channel")

    # Already connected somewhere?
    if bot.voice_clients:
        vc: discord.VoiceClient = bot.voice_clients[0]

        # Check if the existing connection is still valid
        if not vc.is_connected():
            # Clean up the dead connection
            try:
                await vc.disconnect(force=True)
            except:
                pass
            # Wait a moment before reconnecting
            await asyncio.sleep(0.5)
            vc = await channel.connect(self_deaf=True, reconnect=True)
            return vc

        if vc.channel.id == channel_id:
            return vc  # already in the right channel

        await vc.move_to(channel)
        return vc

    # Not connected yet → connect with reconnect enabled
    vc = await channel.connect(self_deaf=True, reconnect=True)
    return vc


@bot.event
async def on_ready():
    global bot_loop
    bot_loop = asyncio.get_running_loop()
    print('We have logged in as {0.user}'.format(bot))


@bot.event
async def on_voice_state_update(member, before, after):
    """Handle voice state changes to detect disconnections"""
    if member.id == bot.user.id:
        # Bot's voice state changed
        if before.channel is not None and after.channel is None:
            print(f"Bot was disconnected from voice channel {before.channel.name}")


def run_api():
    """Run the FastAPI server in a separate thread"""
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")


if __name__ == "__main__":
    # Start the API server in a background thread
    api_thread = threading.Thread(target=run_api, daemon=True)
    api_thread.start()

    # Run the Discord bot (this blocks)
    bot.run(DISCORD_TOKEN)

