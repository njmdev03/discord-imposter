from copy import copy
from random import randint

from discord import state
from dotenv import load_dotenv
import discord
from discord import Activity, ActivityType, Game, Member
from discord.ext import commands
import asyncio
import os

load_dotenv()

auto_ids = []
for guild in os.getenv("AUTO_REFRESH", "").split(","):
    if not guild == "":
        auto_ids.append(discord.Object(id=guild))

intents = discord.Intents.default()

intents.voice_states = True
intents.members = True

bot = commands.Bot(
    command_prefix="!",
    intents=intents
)

games = {}

async def send_dm(member: discord.Member, message: str):
    try:
        await member.send(message)
        return True
    except discord.Forbidden:
        # User has DMs disabled
        return False

def get_disp_name(member: discord.Member):
    if member.nick:
        return member.nick
    if member.global_name:
        return member.global_name
    else:
        return member.name

def get_user_str(arr: list, member: Member = None): # type: ignore
            if not member == None:
                others = copy(arr)
                others.remove(member)
            else:
                others = arr

            out = ""

            if len(others) <= 1:
                out = get_disp_name(others[0])
            elif len(others) <= 2:
                for i, member in enumerate(others):
                    out += f"{get_disp_name(member)}{" and " if i < len(others) - 1 else ""}"
            else:
                for i, member in enumerate(others):
                    out += f"{get_disp_name(member)}{"" if i >= len(others) - 1 else ", and " if i >= len(others) - 2 else ", "}"

            return out

@bot.tree.command(name="invite", description="Get an invite link to add the bot to your server")
async def invite(interaction: discord.Interaction):
    await interaction.response.send_message(
        "https://discord.com/oauth2/authorize?client_id=1529308930856194048&permissions=2147485696&integration_type=0&scope=bot+applications.commands",
        ephemeral=True
    )
    return

@bot.tree.command(name="help", description="Get an explanation of the bot")
async def help(interaction: discord.Interaction):
    await interaction.response.send_message(
        """Use `/roll` while in a voice a call. The bot will dm all users in that call their rolls.
- Use the `imposters` parameter to set the number of imposters (e.g. `1`, `2`, `3`, defaults to `1`). The maximum number of imposters is the number of players in the call.
- Set `include_allies` to `True` and the imposter's dms will include a list of the other imposters they are allied with.

After running `/roll`, you can use `/summary` to see the rolls everyone had. Starting a new game with `/roll` will overwrite this summary with the new game. Summaries are user-specific, so the player who ran `/roll` must be the one to run `/summary`

Use `/invite` to get a new invite link to add the bot to another server

Use `/help` to view this message""",
        ephemeral=True
    )
    return

@bot.tree.command(name="summary", description="Get the players and rolls from the last game")
async def summary(interaction: discord.Interaction):
    member = interaction.user

    if not isinstance(member, Member):
        await interaction.response.send_message(
            "This command can only be used in a server.",
            ephemeral=True
        )
        return

    # FUCK YOU YOU STUPID ASS HOE

    if not games.get(interaction.guild_id) or not games[interaction.guild_id].get(interaction.user.id):
        await interaction.response.send_message(
            "No previous game was found",
            ephemeral=True
        )
        return

    await interaction.response.send_message(games[interaction.guild_id][interaction.user.id])

@bot.tree.command(name="roll", description="Select a random impasta from your current VC")
async def roll(interaction: discord.Interaction, imposters: int = 1, include_allies: bool = False):
    member = interaction.user

    if not isinstance(member, Member):
        await interaction.response.send_message(
            "This command can only be used in a server.",
            ephemeral=True
        )
        return

    if member.voice is None or member.voice.channel is None:
        await interaction.response.send_message(
            "You are not in a voice channel.",
            ephemeral=True
        )
        return

    voice_channel = member.voice.channel

    vc_members = voice_channel.members

    if imposters > len(vc_members):
            await interaction.response.send_message(
                "Must have fewer imposters than members in VC!",
                ephemeral=True
            )
            return

    imposter_list = []
    innocents = copy(vc_members)

    for _ in range(imposters):
        rand = randint(0, len(innocents) - 1)
        print(f"popping {rand}")
        imposter_list.append(innocents.pop(rand))

    print(f"Rolling from members {vc_members}")

    print(f"Messaging imposters {imposter_list} and innocents {innocents}")

    tasks = [
        *(send_dm(member, f"You are {"the" if imposters < 2 else "an"} impasta!{f" You are allied with {get_user_str(imposter_list, member)}!"if include_allies and imposters >= 2 else ""}") for member in imposter_list),
        *(send_dm(member, f"You are innocent!") for member in innocents),
    ]

    results = await asyncio.gather(*tasks)

    print(f"{len(results)}/{len(vc_members)} Messages sent!")

    print(f"Imposters: {[get_disp_name(x) for x in imposter_list]}")
    print(f"Innocents: {[get_disp_name(x) for x in innocents]}")

    print(f"Saving rolls...")

    summary = f"The imposters were {get_user_str(imposter_list) if len(imposter_list) > 0 else "nobody"}, and the innocents were {get_user_str(innocents) if len(innocents) > 0 else "nobody"}"

    guild_table = games.get(interaction.guild_id)

    if guild_table == None:
        guild_table = {}
        games[interaction.guild_id] = guild_table

    guild_table[interaction.user.id] = summary

    await interaction.response.send_message(
        f"Rolls sent, glhf!",
        ephemeral=True
    )

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")

    print("Local commands:")
    for cmd in bot.tree.get_commands():
        print(f"- {cmd.name}")

    synced = await bot.tree.sync()

    for guild in auto_ids:
        print(f"Syncing guild {guild.id}")
        bot.tree.copy_global_to(guild=guild)
        synced = await bot.tree.sync(guild=guild)

    print("Synced commands:")
    for cmd in synced:
        print(f"- {cmd.name}")

    await bot.change_presence(
        status=discord.Status.online,
        activity=Activity(
            type=discord.ActivityType.custom,
            state="Use /help or /invite",
            name="Use /help or /invite"
        )
    )

    print(f"Bot Ready!")

# @bot.event
# async def on_resumed():
#     await bot.change_presence(
#             status=discord.Status.online,
#             activity=discord.Activity(
#                 name="Use /help for commands",
#             )
#         )
#     print(f"Changed bot presence after resume")

bot.run(os.getenv("KEY", ""))
