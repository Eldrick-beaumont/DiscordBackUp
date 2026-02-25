import discord
from discord.ext import commands
import json
import os, datetime, re
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")

# 1. Setup Intents (Crucial for reading message content)
intents = discord.Intents.default()
intents.message_content = True  # Allows the bot to see the text inside messages
intents.members = True # This allows the bot to fetch the member list

bot = commands.Bot(command_prefix="!", intents=intents)

# A simple set to keep track of users we've already downloaded
downloaded_users = set()

@bot.event
async def on_ready():
    print(">>BEEP>>BOOP>>", flush=True)
    print(f'\n>>BEEP>>BOOP>> Logged in as {bot.user.name} (ID: {bot.user.id})', flush=True)
    print(">>BEEP>>BOOP>> Use the command \"!backup_all\" in a text channel to start the backup process.", flush=True)
    print(">>BEEP>>BOOP>>", flush=True)
    
@bot.command()
async def backup_all(ctx):
    # CRITICAL: If the member list is empty, we force the bot to fetch them
    if len(ctx.guild.members) < 2: 
        await ctx.guild.chunk() # This "chunks" the server to fill the cache
    
    # Create a unique path for this specific run
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M")
    server_id = str(ctx.guild.id)
    
    # Path: Data/Servers/123456789/2026-02-24_10-30/
    backup_path = os.path.join("Data", "Servers", server_id, timestamp)
    attach_path = os.path.join(backup_path, "Attachments")
    user_path = os.path.join(backup_path, "Users")
    
    os.makedirs(attach_path, exist_ok=True)
    os.makedirs(user_path, exist_ok=True)
    
    """Command to loop through all channels and save the last 10 messages."""
    await ctx.send("Starting server-wide backup... 📂")

    server_data = {}
    member_cache = {str(m.id): m.display_name for m in ctx.guild.members}

    # ctx.guild is the server where the command was typed
    for channel in ctx.guild.text_channels:
        perms = channel.permissions_for(ctx.guild.me)
        if perms.read_messages and perms.read_message_history:
            print(">>BEEP>>BOOP>>", flush=True)
            print(f">>BEEP>>BOOP>> Backing up: {channel.name}", flush=True)
            channel_messages = []
            
            # Fetching messages 
            async for msg in channel.history(limit=None):
                user_id = str(msg.author.id)
                pfp_filename = f"{user_id}.png"
                pfp_path = os.path.join(user_path, pfp_filename)
                # 1. Download PFP if we haven't seen this user yet
                if user_id not in downloaded_users:
                    if msg.author.avatar:
                        await msg.author.avatar.save(pfp_path)
                    else:
                        # If they have no custom avatar, save the default one
                        await msg.author.default_avatar.save(pfp_path)
                    downloaded_users.add(user_id)
                
                attachments = []
                if msg.attachments:
                    for att in msg.attachments:
                        #download the attachment and save it locally (optional)
                        attachmentName = f"{ctx.guild.name}_{channel.name}_{msg.id}_{att.filename}"
                        await att.save(f"{attach_path}/{attachmentName}")
                        attachments.append(attachmentName)
                
                # CLEAN THE CONTENT: Replace <@ID> with @Name
                content = msg.content
                # This regex looks for <@number> or <@!number> (nicknames)
                mention_pattern = r"<@!?(\d+)>"
                
                def replace_mention(match):
                    user_id = match.group(1)
                    # Check the cache. If not found, it keeps the @ID
                    name = member_cache.get(user_id)
                    if name:
                        return f"@{name}"
                    return f"@{user_id}" # Fallback if user left the server

                clean_content = re.sub(mention_pattern, replace_mention, content)
                
                channel_messages.append({
                    "author": str(msg.author),
                    "author_pfp": pfp_filename,
                    "content": clean_content,
                    "time": msg.created_at.strftime("%Y-%m-%d %H:%M"),
                    "attachments": attachments
                })
            server_data[channel.name] = channel_messages
        else:
            print(f">>BEEP>>BOOP>> Skipped {channel.name} (No Access)", flush=True)
        print(f">>BEEP>>BOOP>> Finished #{channel.name} with {len(channel_messages)} messages.", flush=True)
    
    server = {
        "name": ctx.guild.name,
        "channels": server_data
    }
    # Save to a JSON file
    filename = f"{backup_path}/backup.json"
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(server, f, indent=4, ensure_ascii=False)
    print(">>BEEP>>BOOP>> Backup complete!" , flush=True)
    await ctx.send(f"✅ Backup complete! Saved to {filename}")

bot.run(TOKEN)