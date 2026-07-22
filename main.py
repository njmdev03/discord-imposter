from copy import copy
from random import randint

from dotenv import load_dotenv
import discord
from discord import Member
from discord.ext import commands
import asyncio
import os

load_dotenv()

auto_ids = []
for guild in os.getenv("AUTO_REFRESH", "").split(","):
    auto_ids.append(discord.Object(id=guild))

intents = discord.Intents.default()

intents.voice_states = True
intents.members = True

bot = commands.Bot(
    command_prefix="!",
    intents=intents
)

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

# @bot.tree.command(name="hello", description="Say hello")
# async def hello(interaction: discord.Interaction):
#     await interaction.response.send_message(
#         f"Hello {interaction.user.mention}!",
#         ephemeral=True
#     )

# @bot.tree.command(name="who", description="List people in your voice channel")
# async def who(interaction: discord.Interaction):
#     member = interaction.user

#     if not isinstance(member, Member):
#         await interaction.response.send_message(
#             "This command can only be used in a server.",
#             ephemeral=True
#         )
#         return

#     if member.voice is None or member.voice.channel is None:
#         await interaction.response.send_message(
#             "You are not in a voice channel.",
#             ephemeral=True
#         )
#         return

#     voice_channel = member.voice.channel

#     names = "\n".join(
#         m.display_name for m in voice_channel.members
#     )

#     await interaction.response.send_message(
#         f"Users in {voice_channel.name}:\n{names}"
#     )

@bot.tree.command(name="roll", description="List people in your voice channel")
async def roll(interaction: discord.Interaction, imposters: int = 1, message_imps: bool = False):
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

    def get_imps(member: Member):
            others = copy(imposter_list)

            others.remove(member)

            out = ""

            if len(others) <= 1:
                out = get_disp_name(others[0])
            elif len(others) <= 2:
                for i, member in enumerate(others):
                    out += f"{get_disp_name(member)}{" and " if i < len(others) - 1 else ""}"
            else:
                for i, member in enumerate(others):
                    out += f"{get_disp_name(member)}{"" if i >= len(others) - 1 else ", and " if i >= len(others) - 2 else ", "}"

            # for i, member in enumerate(others):
            #     out += f"{get_disp_name(member)}{", " if i < len(others) - 1 else ""}"

            return out

    tasks = [
        *(send_dm(member, f"You are {"the" if imposters < 2 else "an"} impasta!{f" You are allied with {get_imps(member)}"if message_imps and imposters >= 2 else ""}!") for member in imposter_list),
        *(send_dm(member, f"You are innocent!") for member in innocents),
    ]

    # if message_imps and imposters >= 2:
    #     tasks.append(*(send_dm(member, f"You are allied with {get_imps(member)}") for member in imposter_list))

    results = await asyncio.gather(*tasks)

    print(f"{len(results)}/{len(vc_members)} Messages sent!")

    print(f"Imposters: {[get_disp_name(x) for x in imposter_list]}")
    print(f"Innocents: {[get_disp_name(x) for x in innocents]}")

    await interaction.response.send_message(
        f"Rolls sent, glhf!",
        ephemeral=True
    )

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")
    print(f"Bot Ready!")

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

bot.run(os.getenv("KEY", ""))
