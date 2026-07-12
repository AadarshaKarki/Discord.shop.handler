import discord
from discord.ext import commands
import os
import json
import random
import time
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv

load_dotenv()

# ==================== CONFIGURATION ====================
# All customizable via .env — see .env.shop.example

TOKEN = os.getenv('SHOP_BOT_TOKEN', 'Your token')
COMMAND_PREFIX = os.getenv('COMMAND_PREFIX', '!')
DATA_FILE = os.getenv('SHOP_DATA_FILE', 'shop_data.json')

CURRENCY_NAME = os.getenv('CURRENCY_NAME', 'Coins')
CURRENCY_SYMBOL = os.getenv('CURRENCY_SYMBOL', '🪙')

# --- Earning by chatting ---
CHAT_EARN_MIN = int(os.getenv('CHAT_EARN_MIN', 1))
CHAT_EARN_MAX = int(os.getenv('CHAT_EARN_MAX', 5))
CHAT_EARN_COOLDOWN_SECONDS = int(os.getenv('CHAT_EARN_COOLDOWN_SECONDS', 60))

# --- Daily claim ---
DAILY_AMOUNT = int(os.getenv('DAILY_AMOUNT', 100))

# --- Admin role allowed to manage the shop (in addition to server admins) ---
SHOP_ADMIN_ROLE_NAME = os.getenv('SHOP_ADMIN_ROLE_NAME', '')


# ==================== DATA MANAGEMENT ====================
# Everything lives in one JSON file, shaped like this:
# {
#   "balances": {"user_id": amount},
#   "inventory": {"user_id": {"item_name": quantity}},
#   "last_daily": {"user_id": "iso timestamp"},
#   "shop": {
#       "next_id": 3,
#       "listings": {
#           "1": {"name": "Sword", "price": 100, "type": "item", "description": "..."},
#           "2": {"name": "VIP",   "price": 500, "type": "role", "role_id": 123456789012345678}
#       }
#   }
# }

def default_data():
    return {
        "balances": {},
        "inventory": {},
        "last_daily": {},
        "shop": {"next_id": 1, "listings": {}}
    }


def load_data():
    try:
        with open(DATA_FILE, "r") as f:
            data = json.load(f)
        # Fill in any missing top-level keys (keeps old save files working)
        base = default_data()
        base.update(data)
        base["shop"] = {**default_data()["shop"], **data.get("shop", {})}
        return base
    except (FileNotFoundError, json.JSONDecodeError):
        return default_data()


def save_data():
    try:
        with open(DATA_FILE, "w") as f:
            json.dump(shop_data, f, indent=2)
    except Exception as e:
        print(f"⚠️ Could not save shop data: {e}")


def get_balance(user_id):
    return shop_data["balances"].get(str(user_id), 0)


def add_balance(user_id, amount):
    uid = str(user_id)
    shop_data["balances"][uid] = shop_data["balances"].get(uid, 0) + amount
    save_data()
    return shop_data["balances"][uid]


def add_item_to_inventory(user_id, item_name, qty=1):
    uid = str(user_id)
    shop_data["inventory"].setdefault(uid, {})
    shop_data["inventory"][uid][item_name] = shop_data["inventory"][uid].get(item_name, 0) + qty
    save_data()


shop_data = load_data()


# ==================== BOT SETUP ====================

intents = discord.Intents.default()
intents.message_content = True
intents.members = True  # needed to assign roles

bot = commands.Bot(command_prefix=COMMAND_PREFIX, intents=intents)

# Tracks the last time each user earned coins from chatting, so we don't pay

_last_chat_earn = {}


def is_shop_admin():
    """Custom check: allow real Discord admins, OR anyone with the configured shop-admin role."""
    async def predicate(ctx):
        if ctx.author.guild_permissions.administrator:
            return True
        if SHOP_ADMIN_ROLE_NAME:
            return any(role.name == SHOP_ADMIN_ROLE_NAME for role in ctx.author.roles)
        return False
    return commands.check(predicate)


# ==================== EARNING COINS BY CHATTING ====================

@bot.event
async def on_message(message):
    if message.author.bot:
        return

    if message.guild is not None:  # only pay out for server messages, not DMs
        uid = message.author.id
        now = time.time()
        last_earn = _last_chat_earn.get(uid, 0)

        if now - last_earn >= CHAT_EARN_COOLDOWN_SECONDS:
            earned = random.randint(CHAT_EARN_MIN, CHAT_EARN_MAX)
            add_balance(uid, earned)
            _last_chat_earn[uid] = now

    await bot.process_commands(message)


# ==================== ECONOMY COMMANDS ====================

@bot.command(name='balance', aliases=['bal'])
async def balance(ctx, member: discord.Member = None):
    """Check your (or someone else's) balance"""
    member = member or ctx.author
    bal = get_balance(member.id)
    embed = discord.Embed(
        title=f"{CURRENCY_SYMBOL} {member.display_name}'s Balance",
        description=f"**{bal} {CURRENCY_NAME}**",
        color=discord.Color.gold()
    )
    await ctx.send(embed=embed)


@bot.command(name='daily')
async def daily(ctx):
    """Claim your once-a-day coin reward"""
    uid = str(ctx.author.id)
    now = datetime.now(timezone.utc)

    last_claim_str = shop_data["last_daily"].get(uid)
    if last_claim_str:
        last_claim = datetime.fromisoformat(last_claim_str)
        next_available = last_claim + timedelta(days=1)
        if now < next_available:
            remaining = next_available - now
            hours, remainder = divmod(int(remaining.total_seconds()), 3600)
            minutes = remainder // 60
            await ctx.send(f"⏳ You've already claimed today. Try again in {hours}h {minutes}m.")
            return

    shop_data["last_daily"][uid] = now.isoformat()
    new_balance = add_balance(ctx.author.id, DAILY_AMOUNT)
    save_data()

    await ctx.send(
        f"✅ You claimed your daily reward of **{DAILY_AMOUNT} {CURRENCY_NAME}** {CURRENCY_SYMBOL}!\n"
        f"New balance: **{new_balance} {CURRENCY_NAME}**"
    )


@bot.command(name='leaderboard', aliases=['lb'])
async def leaderboard(ctx, top: int = 10):
    """Show the richest users"""
    sorted_balances = sorted(shop_data["balances"].items(), key=lambda x: x[1], reverse=True)[:top]

    if not sorted_balances:
        await ctx.send("No one has earned any coins yet!")
        return

    lines = []
    for i, (uid, bal) in enumerate(sorted_balances, start=1):
        try:
            user = await bot.fetch_user(int(uid))
            name = user.name
        except Exception:
            name = f"Unknown ({uid})"
        lines.append(f"**{i}.** {name} — {bal} {CURRENCY_NAME}")

    embed = discord.Embed(
        title=f"{CURRENCY_SYMBOL} Leaderboard",
        description="\n".join(lines),
        color=discord.Color.gold()
    )
    await ctx.send(embed=embed)


# ==================== SHOP BROWSING & PURCHASING ====================

@bot.command(name='shop')
async def shop(ctx):
    """View everything currently for sale"""
    listings = shop_data["shop"]["listings"]

    if not listings:
        await ctx.send("The shop is empty right now.")
        return

    embed = discord.Embed(title=f"{CURRENCY_SYMBOL} Shop", color=discord.Color.blue())
    for listing_id, item in listings.items():
        kind_label = "🎭 Role" if item["type"] == "role" else "📦 Item"
        desc = item.get("description", "")
        embed.add_field(
            name=f"#{listing_id} — {item['name']} ({kind_label})",
            value=f"Price: **{item['price']} {CURRENCY_NAME}**" + (f"\n{desc}" if desc else ""),
            inline=False
        )
    embed.set_footer(text=f"Buy with: {COMMAND_PREFIX}buy <id>")
    await ctx.send(embed=embed)


@bot.command(name='buy')
async def buy(ctx, listing_id: str):
    """Purchase an item or role from the shop by its ID"""
    listings = shop_data["shop"]["listings"]

    if listing_id not in listings:
        await ctx.send("❌ No shop listing with that ID. Check `!shop` for valid IDs.")
        return

    item = listings[listing_id]
    price = item["price"]
    balance = get_balance(ctx.author.id)

    if balance < price:
        await ctx.send(f"❌ Not enough {CURRENCY_NAME}! You have {balance}, this costs {price}.")
        return

    if item["type"] == "role":
        role = ctx.guild.get_role(item["role_id"])
        if role is None:
            await ctx.send("❌ That role no longer exists on this server. Contact an admin.")
            return
        if role in ctx.author.roles:
            await ctx.send(f"You already have the **{role.name}** role.")
            return

        add_balance(ctx.author.id, -price)
        await ctx.author.add_roles(role)
        await ctx.send(f"✅ Purchased role **{role.name}** for {price} {CURRENCY_NAME}!")

    else:  # type == "item"
        add_balance(ctx.author.id, -price)
        add_item_to_inventory(ctx.author.id, item["name"])
        await ctx.send(f"✅ Purchased **{item['name']}** for {price} {CURRENCY_NAME}! Check `!inventory`.")


@bot.command(name='inventory', aliases=['inv'])
async def inventory(ctx, member: discord.Member = None):
    """View your (or someone else's) purchased items"""
    member = member or ctx.author
    items = shop_data["inventory"].get(str(member.id), {})

    if not items:
        await ctx.send(f"{member.display_name} has no items.")
        return

    lines = [f"**{name}** x{qty}" for name, qty in items.items()]
    embed = discord.Embed(
        title=f"🎒 {member.display_name}'s Inventory",
        description="\n".join(lines),
        color=discord.Color.purple()
    )
    await ctx.send(embed=embed)


# ==================== ADMIN COMMANDS ====================

@bot.command(name='additem')
@is_shop_admin()
async def additem(ctx, name: str, price: int, *, description: str = ""):
    """Add a purchasable item to the shop. Usage: !additem "Sword" 100 A sharp blade"""
    listing_id = str(shop_data["shop"]["next_id"])
    shop_data["shop"]["listings"][listing_id] = {
        "name": name,
        "price": price,
        "type": "item",
        "description": description
    }
    shop_data["shop"]["next_id"] += 1
    save_data()
    await ctx.send(f"✅ Added item **{name}** (#{listing_id}) for {price} {CURRENCY_NAME}.")


@bot.command(name='addrole')
@is_shop_admin()
async def addrole(ctx, role: discord.Role, price: int):
    """Add a purchasable Discord role to the shop. Usage: !addrole @VIP 500"""
    listing_id = str(shop_data["shop"]["next_id"])
    shop_data["shop"]["listings"][listing_id] = {
        "name": role.name,
        "price": price,
        "type": "role",
        "role_id": role.id
    }
    shop_data["shop"]["next_id"] += 1
    save_data()
    await ctx.send(f"✅ Added role **{role.name}** (#{listing_id}) for {price} {CURRENCY_NAME}.")


@bot.command(name='removelisting')
@is_shop_admin()
async def removelisting(ctx, listing_id: str):
    """Remove an item or role from the shop by ID"""
    if listing_id in shop_data["shop"]["listings"]:
        removed = shop_data["shop"]["listings"].pop(listing_id)
        save_data()
        await ctx.send(f"🗑️ Removed **{removed['name']}** (#{listing_id}) from the shop.")
    else:
        await ctx.send("❌ No listing with that ID.")


@bot.command(name='givecoins')
@is_shop_admin()
async def givecoins(ctx, member: discord.Member, amount: int):
    """Give (or remove, with a negative number) coins to a user"""
    new_balance = add_balance(member.id, amount)
    await ctx.send(f"✅ {member.display_name}'s new balance: {new_balance} {CURRENCY_NAME}.")


@additem.error
@addrole.error
@removelisting.error
@givecoins.error
async def admin_command_error(ctx, error):
    if isinstance(error, commands.CheckFailure):
        await ctx.send("❌ You don't have permission to manage the shop.")
    else:
        await ctx.send(f"❌ Error: {error}")


# ==================== START BOT ====================

if __name__ == "__main__":
    bot.run(TOKEN)