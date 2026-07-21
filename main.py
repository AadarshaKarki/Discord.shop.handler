import discord
from discord.ext import commands
import asyncio, os, json
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv('SHOP_BOT_TOKEN')
COMMAND_PREFIX = os.getenv('COMMAND_PREFIX', '!')
DATA_FILE = os.getenv('SHOP_DATA_FILE', 'shop_data.json')
CURRENCY_NAME = os.getenv('CURRENCY_NAME', 'Coins')
CURRENCY_SYMBOL = os.getenv('CURRENCY_SYMBOL', '🪙')
SHOP_ADMIN_ROLE_NAME = os.getenv('SHOP_ADMIN_ROLE_NAME', '')

def safe_int(key, default):
    try: return int(os.getenv(key, default))
    except ValueError: raise SystemExit(f"❌ {key} must be a number. Check your .env file.")

DAILY_AMOUNT = safe_int('DAILY_AMOUNT', 100)
PAY_MIN_AMOUNT = safe_int('PAY_MIN_AMOUNT', 1)
MAX_TRANSACTION_LOG = safe_int('MAX_TRANSACTION_LOG', 200)
try:
    PAY_FEE_PERCENT = max(0.0, min(100.0, float(os.getenv('PAY_FEE_PERCENT', 0))))
except ValueError:
    raise SystemExit("❌ PAY_FEE_PERCENT must be a number between 0 and 100. Check your .env file.")

EMBED_FIELD_VALUE_LIMIT = 1024
EMBED_DESCRIPTION_LIMIT = 4096

def default_data():
    return {"balances": {}, "inventory": {}, "last_daily": {},
            "shop": {"next_id": 1, "listings": {}}, "transactions": []}

def load_data():
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default_data()
    base = default_data()
    base.update(data)
    base["shop"] = {**default_data()["shop"], **data.get("shop", {})}
    base.setdefault("transactions", [])
    return base

def save_data():
    tmp = f"{DATA_FILE}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(shop_data, f, indent=2, ensure_ascii=False)
        os.replace(tmp, DATA_FILE)
    except Exception as e:
        print(f"⚠️ Could not save: {e}")
        if os.path.exists(tmp): os.remove(tmp)

shop_data = load_data()

def get_balance(uid): return shop_data["balances"].get(str(uid), 0)

def add_balance(uid, amount, autosave=True):
    uid = str(uid)
    shop_data["balances"][uid] = shop_data["balances"].get(uid, 0) + amount
    if autosave: save_data()
    return shop_data["balances"][uid]

def add_item_to_inventory(uid, item, qty=1, autosave=True):
    uid = str(uid)
    inv = shop_data["inventory"].setdefault(uid, {})
    inv[item] = inv.get(item, 0) + qty
    if autosave: save_data()

def log_transaction(sender, receiver, amount, fee):
    shop_data["transactions"].append({
        "from": str(sender), "to": str(receiver),
        "amount": amount, "fee": fee,
        "timestamp": datetime.now(timezone.utc).isoformat()
    })
    if len(shop_data["transactions"]) > MAX_TRANSACTION_LOG:
        shop_data["transactions"] = shop_data["transactions"][-MAX_TRANSACTION_LOG:]

def transfer_coins(sender, receiver, amount, fee_percent):
    if amount <= 0: return False, f"Amount must be positive."
    if amount < PAY_MIN_AMOUNT: return False, f"Minimum payment is {PAY_MIN_AMOUNT} {CURRENCY_NAME}."
    if str(sender) == str(receiver): return False, "You can't pay yourself."
    if get_balance(sender) < amount: return False, f"Insufficient balance."
    fee = int(amount * fee_percent / 100)
    received = amount - fee
    add_balance(sender, -amount, autosave=False)
    add_balance(receiver, received, autosave=False)
    log_transaction(sender, receiver, amount, fee)
    save_data()
    return True, received

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix=COMMAND_PREFIX, intents=intents,
                   allowed_mentions=discord.AllowedMentions.none(), case_insensitive=True)

_user_locks = {}
def get_user_lock(uid):
    uid = str(uid)
    if uid not in _user_locks: _user_locks[uid] = asyncio.Lock()
    return _user_locks[uid]

async def resolve_user(uid_str):
    try: uid = int(uid_str)
    except: return None
    user = bot.get_user(uid) or await bot.fetch_user(uid)
    return user

def is_shop_admin():
    async def pred(ctx):
        if not ctx.guild: return False
        if ctx.author.guild_permissions.administrator: return True
        return SHOP_ADMIN_ROLE_NAME and any(r.name == SHOP_ADMIN_ROLE_NAME for r in ctx.author.roles)
    return commands.check(pred)

@bot.event
async def on_ready():
    print(f'✅ {bot.user} online | prefix="{COMMAND_PREFIX}" | file="{DATA_FILE}" | servers={len(bot.guilds)}')
    if not bot.intents.message_content:
        print("⚠️ WARNING: message_content intent missing!")

@bot.event
async def on_message(msg):
    if not msg.author.bot: await bot.process_commands(msg)

@bot.event
async def on_command_error(ctx, err):
    if isinstance(err, commands.CommandNotFound): return
    msgs = {
        commands.NoPrivateMessage: "❌ This command only works in a server.",
        commands.CheckFailure: "❌ You don't have permission.",
        commands.MemberNotFound: "❌ Member not found.",
        commands.RoleNotFound: "❌ Role not found.",
        commands.CommandOnCooldown: f"⏳ Slow down! Try in {err.retry_after:.1f}s."
    }
    for cls, msg in msgs.items():
        if isinstance(err, cls): return await ctx.send(msg)
    if isinstance(err, commands.MissingRequiredArgument):
        await ctx.send(f"❌ Missing argument: `{err.param.name}`.")
    elif isinstance(err, commands.BadArgument):
        await ctx.send(f"❌ Invalid input: {err}")
    else:
        print(f"⚠️ Error in '{ctx.command}': {err}")
        await ctx.send("❌ Something went wrong.")

@bot.command(name='help')
@commands.cooldown(1, 3, commands.BucketType.user)
async def help_cmd(ctx):
    p = COMMAND_PREFIX
    emb = discord.Embed(title="🛒 Shop Bot Help",
                        description=f"**Prefix:** `{p}` | **Currency:** {CURRENCY_SYMBOL} {CURRENCY_NAME}",
                        color=discord.Color.blurple())
    emb.add_field(name=f"`{p}balance [@user]`", value="Check balance.", inline=False)
    emb.add_field(name=f"`{p}daily`", value=f"Claim {DAILY_AMOUNT} {CURRENCY_NAME} daily.", inline=False)
    emb.add_field(name=f"`{p}pay @user <amount>`", value="Send coins.", inline=False)
    emb.add_field(name=f"`{p}leaderboard`", value="Richest members.", inline=False)
    emb.add_field(name=f"`{p}shop`", value="View shop.", inline=False)
    emb.add_field(name=f"`{p}buy <ID>`", value="Buy listing.", inline=False)
    emb.add_field(name=f"`{p}inventory`", value="Your items.", inline=False)
    emb.add_field(name="🔒 Admin", value="`additem`,`addrole`,`removelisting`,`givecoins`,`paylog`", inline=False)
    await ctx.send(embed=emb)

@bot.command(name='balance', aliases=['bal'])
async def balance(ctx, member: discord.Member = None):
    member = member or ctx.author
    bal = get_balance(member.id)
    await ctx.send(embed=discord.Embed(title=f"{CURRENCY_SYMBOL} {member.display_name}'s Balance",
                                       description=f"**{bal} {CURRENCY_NAME}**", color=discord.Color.gold()))

@bot.command(name='daily')
@commands.cooldown(1, 5, commands.BucketType.user)
async def daily(ctx):
    uid = str(ctx.author.id)
    now = datetime.now(timezone.utc)
    async with get_user_lock(ctx.author.id):
        last = shop_data["last_daily"].get(uid)
        if last:
            last_time = datetime.fromisoformat(last)
            if now < last_time + timedelta(days=1):
                rem = (last_time + timedelta(days=1)) - now
                h, m = divmod(int(rem.total_seconds()), 3600)[0], divmod(int(rem.total_seconds()), 3600)[1]//60
                return await ctx.send(f"⏳ Already claimed today. Try in {h}h {m}m.")
        shop_data["last_daily"][uid] = now.isoformat()
        new_bal = add_balance(ctx.author.id, DAILY_AMOUNT, autosave=False)
        save_data()
    await ctx.send(f"✅ Claimed **{DAILY_AMOUNT} {CURRENCY_NAME}** {CURRENCY_SYMBOL}! New balance: **{new_bal}**")

@bot.command(name='pay')
@commands.guild_only()
@commands.cooldown(1, 3, commands.BucketType.user)
async def pay(ctx, member: discord.Member, amount: int):
    if amount <= 0: return await ctx.send(f"❌ Amount must be positive.")
    if member.bot: return await ctx.send("❌ Can't pay bots.")
    s, r = ctx.author.id, member.id
    l1, l2 = get_user_lock(s), get_user_lock(r)
    if s > r: l1, l2 = l2, l1
    async with l1, l2:
        ok, res = transfer_coins(s, r, amount, PAY_FEE_PERCENT)
    if not ok: return await ctx.send(f"❌ {res}")
    fee = amount - res
    fee_note = f" (fee: {fee} {CURRENCY_NAME})" if fee else ""
    await ctx.send(f"✅ {ctx.author.display_name} → {member.display_name}: **{res} {CURRENCY_NAME}**{fee_note}")

@bot.command(name='paylog')
@commands.guild_only()
@is_shop_admin()
async def paylog(ctx, count: int = 10):
    count = max(1, min(count, 50))
    recent = shop_data["transactions"][-count:][::-1]
    if not recent: return await ctx.send("No payments yet.")
    lines = []
    for tx in recent:
        s = await resolve_user(tx["from"]) or tx["from"]
        r = await resolve_user(tx["to"]) or tx["to"]
        fee = f" (fee: {tx['fee']})" if tx.get("fee") else ""
        lines.append(f"{s} → {r}: {tx['amount']} {CURRENCY_NAME}{fee}")
    await ctx.send(embed=discord.Embed(title="📜 Recent Payments",
                                       description="\n".join(lines)[:EMBED_DESCRIPTION_LIMIT],
                                       color=discord.Color.dark_gold()))

@bot.command(name='leaderboard', aliases=['lb'])
async def leaderboard(ctx, top: int = 10):
    top = max(1, min(top, 25))
    sorted_bals = sorted(shop_data["balances"].items(), key=lambda x: x[1], reverse=True)[:top]
    if not sorted_bals: return await ctx.send("No one has earned coins yet!")
    lines = []
    for i, (uid, bal) in enumerate(sorted_bals, 1):
        user = await resolve_user(uid) or f"Unknown ({uid})"
        lines.append(f"**{i}.** {user} — {bal} {CURRENCY_NAME}")
    await ctx.send(embed=discord.Embed(title=f"{CURRENCY_SYMBOL} Leaderboard",
                                       description="\n".join(lines)[:EMBED_DESCRIPTION_LIMIT],
                                       color=discord.Color.gold()))

@bot.command(name='shop')
@commands.guild_only()
async def shop(ctx):
    listings = shop_data["shop"]["listings"]
    if not listings: return await ctx.send("Shop empty.")
    fields = []
    for lid, item in listings.items():
        kind = "🎭 Role" if item["type"] == "role" else "📦 Item"
        desc = item.get("description", "")
        val = f"Price: **{item['price']} {CURRENCY_NAME}**" + (f"\n{desc}" if desc else "")
        if len(val) > EMBED_FIELD_VALUE_LIMIT: val = val[:EMBED_FIELD_VALUE_LIMIT-1] + "…"
        fields.append((f"#{lid} — {item['name']} ({kind})", val))
    emb = discord.Embed(title=f"{CURRENCY_SYMBOL} Shop", color=discord.Color.blue())
    for i, (name, val) in enumerate(fields):
        if i > 0 and i % 25 == 0:
            emb.set_footer(text=f"Buy with: {COMMAND_PREFIX}buy <id>")
            await ctx.send(embed=emb)
            emb = discord.Embed(title=f"{CURRENCY_SYMBOL} Shop (cont.)", color=discord.Color.blue())
        emb.add_field(name=name, value=val, inline=False)
    emb.set_footer(text=f"Buy with: {COMMAND_PREFIX}buy <id>")
    await ctx.send(embed=emb)

@bot.command(name='buy')
@commands.guild_only()
@commands.cooldown(1, 3, commands.BucketType.user)
async def buy(ctx, listing_id: str):
    async with get_user_lock(ctx.author.id):
        item = shop_data["shop"]["listings"].get(listing_id)
        if not item: return await ctx.send("❌ Invalid listing ID.")
        if get_balance(ctx.author.id) < item["price"]:
            return await ctx.send(f"❌ Not enough {CURRENCY_NAME}.")
        if item["type"] == "role":
            role = ctx.guild.get_role(item["role_id"])
            if not role: return await ctx.send("❌ Role no longer exists.")
            if role in ctx.author.roles: return await ctx.send(f"You already have that role.")
            try: await ctx.author.add_roles(role, reason=f"Shop #{listing_id}")
            except discord.Forbidden: return await ctx.send("❌ I lack permission to give that role. Not charged.")
            except: return await ctx.send("❌ Error adding role. Not charged.")
            add_balance(ctx.author.id, -item["price"])
            await ctx.send(f"✅ Bought role **{role.name}** for {item['price']} {CURRENCY_NAME}!")
        else:
            try: add_item_to_inventory(ctx.author.id, item["name"], autosave=False)
            except: return await ctx.send("❌ Error adding item. Not charged.")
            add_balance(ctx.author.id, -item["price"])
            await ctx.send(f"✅ Bought **{item['name']}** for {item['price']} {CURRENCY_NAME}! Check `{COMMAND_PREFIX}inventory`.")

@bot.command(name='inventory', aliases=['inv'])
async def inventory(ctx, member: discord.Member = None):
    member = member or ctx.author
    items = shop_data["inventory"].get(str(member.id), {})
    if not items: return await ctx.send(f"{member.display_name} has no items.")
    lines = [f"**{n}** x{q}" for n, q in items.items()]
    await ctx.send(embed=discord.Embed(title=f"🎒 {member.display_name}'s Inventory",
                                       description="\n".join(lines)[:EMBED_DESCRIPTION_LIMIT],
                                       color=discord.Color.purple()))

@bot.command(name='additem')
@commands.guild_only()
@is_shop_admin()
@commands.cooldown(1, 3, commands.BucketType.user)
async def additem(ctx, name: str, price: int, *, description: str = ""):
    if price <= 0: return await ctx.send(f"❌ Price must be positive.")
    if any(l["name"].lower() == name.lower() for l in shop_data["shop"]["listings"].values()):
        return await ctx.send(f"❌ Name already exists.")
    lid = str(shop_data["shop"]["next_id"])
    shop_data["shop"]["listings"][lid] = {"name": name, "price": price, "type": "item", "description": description}
    shop_data["shop"]["next_id"] += 1
    save_data()
    await ctx.send(f"✅ Added item **{name}** (#{lid}) for {price} {CURRENCY_NAME}.")

@bot.command(name='addrole')
@commands.guild_only()
@is_shop_admin()
@commands.cooldown(1, 3, commands.BucketType.user)
async def addrole(ctx, role: discord.Role, price: int):
    if price <= 0: return await ctx.send(f"❌ Price must be positive.")
    for l in shop_data["shop"]["listings"].values():
        if l["name"].lower() == role.name.lower() or (l["type"] == "role" and l.get("role_id") == role.id):
            return await ctx.send(f"❌ Role already in shop.")
    lid = str(shop_data["shop"]["next_id"])
    shop_data["shop"]["listings"][lid] = {"name": role.name, "price": price, "type": "role", "role_id": role.id}
    shop_data["shop"]["next_id"] += 1
    save_data()
    await ctx.send(f"✅ Added role **{role.name}** (#{lid}) for {price} {CURRENCY_NAME}.")

@bot.command(name='removelisting')
@commands.guild_only()
@is_shop_admin()
@commands.cooldown(1, 3, commands.BucketType.user)
async def removelisting(ctx, listing_id: str):
    if listing_id not in shop_data["shop"]["listings"]:
        return await ctx.send("❌ No listing with that ID.")
    removed = shop_data["shop"]["listings"].pop(listing_id)
    save_data()
    await ctx.send(f"🗑️ Removed **{removed['name']}** (#{listing_id}).")

@bot.command(name='givecoins')
@commands.guild_only()
@is_shop_admin()
async def givecoins(ctx, member: discord.Member, amount: int):
    if amount <= 0: return await ctx.send(f"❌ Amount must be positive.")
    async with get_user_lock(member.id):
        new_bal = add_balance(member.id, amount)
    await ctx.send(f"✅ {member.display_name}'s new balance: {new_bal} {CURRENCY_NAME}.")

if __name__ == "__main__":
    if not TOKEN:
        raise SystemExit("❌ SHOP_BOT_TOKEN not set. Create a .env file (see .env.example).")
    bot.run(TOKEN)