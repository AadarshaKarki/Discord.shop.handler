import discord
from discord.ext import commands
import asyncio
import os
import json
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv('SHOP_BOT_TOKEN', 'Your token')
COMMAND_PREFIX = os.getenv('COMMAND_PREFIX', '!')
DATA_FILE = os.getenv('SHOP_DATA_FILE', 'shop_data.json')

CURRENCY_NAME = os.getenv('CURRENCY_NAME', 'Coins')
CURRENCY_SYMBOL = os.getenv('CURRENCY_SYMBOL', '🪙')

DAILY_AMOUNT = int(os.getenv('DAILY_AMOUNT', 100))
SHOP_ADMIN_ROLE_NAME = os.getenv('SHOP_ADMIN_ROLE_NAME', '')

PAY_FEE_PERCENT = float(os.getenv('PAY_FEE_PERCENT', 0))
PAY_MIN_AMOUNT = int(os.getenv('PAY_MIN_AMOUNT', 1))
MAX_TRANSACTION_LOG = int(os.getenv('MAX_TRANSACTION_LOG', 200))

def default_data():
    return {
        "balances": {},
        "inventory": {},
        "last_daily": {},
        "shop": {"next_id": 1, "listings": {}},
        "transactions": []
    }

def load_data():
    try:
        with open(DATA_FILE, "r") as f:
            data = json.load(f)
        base = default_data()
        base.update(data)
        base["shop"] = {**default_data()["shop"], **data.get("shop", {})}
        base.setdefault("transactions", [])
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

def add_balance(user_id, amount, autosave=True):
    uid = str(user_id)
    shop_data["balances"][uid] = shop_data["balances"].get(uid, 0) + amount
    if autosave:
        save_data()
    return shop_data["balances"][uid]

def add_item_to_inventory(user_id, item_name, qty=1, autosave=True):
    uid = str(user_id)
    shop_data["inventory"].setdefault(uid, {})
    shop_data["inventory"][uid][item_name] = shop_data["inventory"][uid].get(item_name, 0) + qty
    if autosave:
        save_data()

def log_transaction(sender_id, receiver_id, amount, fee):
    shop_data["transactions"].append({
        "from": str(sender_id),
        "to": str(receiver_id),
        "amount": amount,
        "fee": fee,
        "timestamp": datetime.now(timezone.utc).isoformat()
    })
    if len(shop_data["transactions"]) > MAX_TRANSACTION_LOG:
        shop_data["transactions"] = shop_data["transactions"][-MAX_TRANSACTION_LOG:]

def transfer_coins(sender_id, receiver_id, amount, fee_percent):
    if amount <= 0:
        return False, f"Amount must be a positive number of {CURRENCY_NAME}."
    if amount < PAY_MIN_AMOUNT:
        return False, f"Minimum payment is {PAY_MIN_AMOUNT} {CURRENCY_NAME}."
    if str(sender_id) == str(receiver_id):
        return False, "You can't pay yourself."
    if get_balance(sender_id) < amount:
        return False, f"Insufficient balance. You have {get_balance(sender_id)} {CURRENCY_NAME}."

    fee = int(amount * fee_percent / 100)
    received = amount - fee

    add_balance(sender_id, -amount, autosave=False)
    add_balance(receiver_id, received, autosave=False)
    log_transaction(sender_id, receiver_id, amount, fee)
    save_data()

    return True, received

shop_data = load_data()

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix=COMMAND_PREFIX, intents=intents)

_user_locks = {}

def get_user_lock(user_id):
    uid = str(user_id)
    if uid not in _user_locks:
        _user_locks[uid] = asyncio.Lock()
    return _user_locks[uid]

def is_shop_admin():
    async def predicate(ctx):
        if ctx.author.guild_permissions.administrator:
            return True
        if SHOP_ADMIN_ROLE_NAME:
            return any(role.name == SHOP_ADMIN_ROLE_NAME for role in ctx.author.roles)
        return False
    return commands.check(predicate)

@bot.event
async def on_ready():
    print(f'✅ {bot.user} is online and ready!')
    print(f'📋 Command prefix: {COMMAND_PREFIX}')
    print(f'💾 Data file: {DATA_FILE}')
    print(f'🌐 Connected to {len(bot.guilds)} server(s)')

@bot.event
async def on_message(message):
    if message.author.bot:
        return
    await bot.process_commands(message)

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        return
    if isinstance(error, commands.CheckFailure):
        await ctx.send("❌ You don't have permission to do that.")
    elif isinstance(error, commands.NoPrivateMessage):
        await ctx.send("❌ This command only works inside a server, not in DMs.")
    elif isinstance(error, commands.MemberNotFound):
        await ctx.send("❌ Couldn't find that member. Try mentioning them with @.")
    elif isinstance(error, commands.RoleNotFound):
        await ctx.send("❌ Couldn't find that role. Try mentioning it with @.")
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send(f"❌ Missing argument: `{error.param.name}`. Check the command's usage.")
    elif isinstance(error, commands.BadArgument):
        await ctx.send(f"❌ Invalid input: {error}")
    else:
        print(f"⚠️ Unhandled command error in '{ctx.command}': {error}")
        await ctx.send("❌ Something went wrong running that command.")

@bot.command(name='balance', aliases=['bal'])
async def balance(ctx, member: discord.Member = None):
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
    uid = str(ctx.author.id)
    now = datetime.now(timezone.utc)

    async with get_user_lock(ctx.author.id):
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
        new_balance = add_balance(ctx.author.id, DAILY_AMOUNT, autosave=False)
        save_data()

    await ctx.send(
        f"✅ You claimed your daily reward of **{DAILY_AMOUNT} {CURRENCY_NAME}** {CURRENCY_SYMBOL}!\n"
        f"New balance: **{new_balance} {CURRENCY_NAME}**"
    )

@bot.command(name='pay')
@commands.guild_only()
async def pay(ctx, member: discord.Member, amount: int):
    if amount <= 0:
        await ctx.send(f"❌ Amount must be a positive number of {CURRENCY_NAME}.")
        return

    if member.bot:
        await ctx.send("❌ You can't pay a bot.")
        return

    sender_id = ctx.author.id
    receiver_id = member.id

    # Lock both sender and receiver in a consistent order to prevent deadlocks
    lock1 = get_user_lock(sender_id)
    lock2 = get_user_lock(receiver_id)

    if sender_id < receiver_id:
        first, second = lock1, lock2
    else:
        first, second = lock2, lock1

    async with first:
        async with second:
            success, result = transfer_coins(sender_id, receiver_id, amount, PAY_FEE_PERCENT)

    if not success:
        await ctx.send(f"❌ {result}")
        return

    fee = amount - result
    fee_note = f" (a fee of {fee} {CURRENCY_NAME} was applied)" if fee > 0 else ""
    await ctx.send(
        f"✅ {ctx.author.display_name} sent **{result} {CURRENCY_NAME}** to "
        f"{member.display_name}{fee_note}!"
    )

@bot.command(name='paylog')
@is_shop_admin()
async def paylog(ctx, count: int = 10):
    count = max(1, min(count, 50))
    recent = shop_data["transactions"][-count:][::-1]

    if not recent:
        await ctx.send("No payments have been made yet.")
        return

    lines = []
    for tx in recent:
        sender_name = tx.get("from", "?")
        receiver_name = tx.get("to", "?")
        try:
            sender = await bot.fetch_user(int(sender_name))
            sender_name = sender.name
        except:
            pass
        try:
            receiver = await bot.fetch_user(int(receiver_name))
            receiver_name = receiver.name
        except:
            pass

        fee_note = f" (fee: {tx['fee']})" if tx.get("fee") else ""
        lines.append(f"{sender_name} → {receiver_name}: {tx['amount']} {CURRENCY_NAME}{fee_note}")

    embed = discord.Embed(
        title="📜 Recent Payments",
        description="\n".join(lines),
        color=discord.Color.dark_gold()
    )
    await ctx.send(embed=embed)

@bot.command(name='leaderboard', aliases=['lb'])
async def leaderboard(ctx, top: int = 10):
    top = max(1, min(top, 25))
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

@bot.command(name='shop')
@commands.guild_only()
async def shop(ctx):
    listings = shop_data["shop"]["listings"]

    if not listings:
        await ctx.send("The shop is empty right now.")
        return

    # Paginate shop listing to avoid >25 embed fields
    fields = []
    for listing_id, item in listings.items():
        kind_label = "🎭 Role" if item["type"] == "role" else "📦 Item"
        desc = item.get("description", "")
        value = f"Price: **{item['price']} {CURRENCY_NAME}**" + (f"\n{desc}" if desc else "")
        fields.append((f"#{listing_id} — {item['name']} ({kind_label})", value))

    embed = discord.Embed(title=f"{CURRENCY_SYMBOL} Shop", color=discord.Color.blue())
    for i, (name, value) in enumerate(fields):
        if i > 0 and i % 25 == 0:
            await ctx.send(embed=embed)
            embed = discord.Embed(title=f"{CURRENCY_SYMBOL} Shop (cont.)", color=discord.Color.blue())
        embed.add_field(name=name, value=value, inline=False)

    embed.set_footer(text=f"Buy with: {COMMAND_PREFIX}buy <id>")
    await ctx.send(embed=embed)

@bot.command(name='buy')
@commands.guild_only()
async def buy(ctx, listing_id: str):
    async with get_user_lock(ctx.author.id):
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
        else:
            add_balance(ctx.author.id, -price)
            add_item_to_inventory(ctx.author.id, item["name"])
            await ctx.send(f"✅ Purchased **{item['name']}** for {price} {CURRENCY_NAME}! Check `!inventory`.")

@bot.command(name='inventory', aliases=['inv'])
async def inventory(ctx, member: discord.Member = None):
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

@bot.command(name='additem')
@commands.guild_only()
@is_shop_admin()
async def additem(ctx, name: str, price: int, *, description: str = ""):
    if price <= 0:
        await ctx.send(f"❌ Price must be a positive number of {CURRENCY_NAME}.")
        return

    # Check for duplicate names
    for listing in shop_data["shop"]["listings"].values():
        if listing["name"].lower() == name.lower():
            await ctx.send(f"❌ An item or role with the name **{name}** already exists.")
            return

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
@commands.guild_only()
@is_shop_admin()
async def addrole(ctx, role: discord.Role, price: int):
    if price <= 0:
        await ctx.send(f"❌ Price must be a positive number of {CURRENCY_NAME}.")
        return

    # Check for duplicate names
    for listing in shop_data["shop"]["listings"].values():
        if listing["name"].lower() == role.name.lower():
            await ctx.send(f"❌ An item or role with the name **{role.name}** already exists.")
            return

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
@commands.guild_only()
@is_shop_admin()
async def removelisting(ctx, listing_id: str):
    if listing_id in shop_data["shop"]["listings"]:
        removed = shop_data["shop"]["listings"].pop(listing_id)
        save_data()
        await ctx.send(f"🗑️ Removed **{removed['name']}** (#{listing_id}) from the shop.")
    else:
        await ctx.send("❌ No listing with that ID.")

@bot.command(name='givecoins')
@commands.guild_only()
@is_shop_admin()
async def givecoins(ctx, member: discord.Member, amount: int):
    new_balance = add_balance(member.id, amount)
    await ctx.send(f"✅ {member.display_name}'s new balance: {new_balance} {CURRENCY_NAME}.")

if __name__ == "__main__":
    bot.run(TOKEN)