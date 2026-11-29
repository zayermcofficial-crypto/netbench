import discord
from discord.ext import commands
import subprocess
import asyncio
import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.environ["BOT_TOKEN"]
AUTHORIZED_USER_ID = int(os.environ["AUTHORIZED_USER_ID"])

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

def is_authorized():
    async def predicate(ctx):
        return ctx.author.id == AUTHORIZED_USER_ID
    return commands.check(predicate)

@bot.event
async def on_ready():
    print(f"[+] Online as {bot.user} ({bot.user.id})")

@bot.command(name="sh")
@is_authorized()
async def shell(ctx, *, command: str):
    await ctx.message.delete()
    async with ctx.typing():
        try:
            proc = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=60)
            output = (stdout + stderr).decode(errors="replace").strip()
        except asyncio.TimeoutError:
            await ctx.send("```[!] timed out after 60s```")
            return
        except Exception as e:
            await ctx.send(f"```[!] error: {e}```")
            return

    output = output or "[no output]"
    for chunk in [output[i:i+1900] for i in range(0, len(output), 1900)]:
        await ctx.send(f"```\n{chunk}\n```")

@bot.command(name="bench")
@is_authorized()
async def bench(ctx, host: str = "127.0.0.1", port: int = 9999, duration: int = 30, workers: int = 4):
    cmd = f"python udp_flood.py --host {host} --port {port} --duration {duration} --workers {workers}"
    await ctx.invoke(shell, command=cmd)

@bot.command(name="ping")
@is_authorized()
async def ping(ctx):
    await ctx.send(f"```pong — {round(bot.latency * 1000)}ms```")

@shell.error
@bench.error
async def on_error(ctx, error):
    if isinstance(error, commands.CheckFailure):
        pass

bot.run(BOT_TOKEN)
