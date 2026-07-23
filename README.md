# 🏪 Discord Shop Bot

A complete economy & shop system for your Discord server — members earn virtual currency by chatting, claim daily rewards, pay each other directly, and spend it all in a fully customizable shop. No coding required — just configure and run.

## ✨ Features

| Feature                  | Description                                                                                                             |
| ------------------------ | ----------------------------------------------------------------------------------------------------------------------- |
| 💬 Chat Earning          | Earn random coins just by being active in your server (with anti-spam cooldown).                                        |
| 📅 Daily Rewards         | Claim a fixed bonus every 24 hours with `!daily`.                                                                       |
| 💸 Peer-to-Peer Payments | Send coins directly to another member with `!pay`.                                                                      |
| 🛒 Custom Shop           | Admins list items (tracked in inventory) or Discord roles (auto-assigned on purchase).                                  |
| 👑 Role Purchases        | Buy a role listing → bot instantly grants it to you.                                                                    |
| 📦 Item Purchases        | Buy an item → it's added to your personal `!inventory`.                                                                 |
| 🏆 Leaderboard           | See who's the richest in the server.                                                                                    |
| 📜 Payment History       | Admins can review recent transfers with `!paylog`.                                                                      |
| 💾 Persistent Storage    | All data saved to a JSON file — survives bot restarts.                                                                  |
| ⚙️ Fully Configurable    | Currency name, earn rates, cooldowns, fees, and more via `.env`.                                                        |
| 🛡️ Safe by Default       | Server-only commands are guarded against DM crashes; all errors return clear chat messages instead of failing silently. |

## 🛠️ Requirements

- Python 3.10+
- A Discord Bot Application ([create one here](https://discord.com/developers/applications))
- Enable these intents in the Developer Portal, under your bot's settings:
  - ✅ Message Content Intent
  - ✅ Server Members Intent (needed to assign roles)
- Make sure your bot's role is positioned **above** any roles you plan to sell.

## 🚀 Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/AadarshaKarki/Discord.shop.handler.git
cd Discord.shop.handler
pip install -r requirements.txt
```

### 2. Configure

Copy the example environment file and edit it:

```bash
cp .env.shop.example .env
```

Open `.env` and fill in your details:

```env
SHOP_BOT_TOKEN=your-bot-token-here
COMMAND_PREFIX=!
CURRENCY_NAME=Coins
CURRENCY_SYMBOL=🪙
CHAT_EARN_MIN=1
CHAT_EARN_MAX=5
CHAT_EARN_COOLDOWN_SECONDS=60
DAILY_AMOUNT=100
SHOP_DATA_FILE=shop_data.json
SHOP_ADMIN_ROLE_NAME=Shop Manager
PAY_FEE_PERCENT=0
PAY_MIN_AMOUNT=1
```

### 3. Run

```bash
python main.py
```

On success, your console will show:

```
✅ YourBotName is online and ready!
📋 Command prefix: !
💾 Data file: shop_data.json
🌐 Connected to 1 server(s)
```

🎉 Your bot is now live!

## ✨ What can it do?

- 💰 **Wallets** – every member starts at 0 and can earn/spend coins.
- 🎁 **Daily reward** – `!daily` gives coins every 24 hours (amount adjustable).
- 💸 **Pay anyone** – send coins with `!pay @user`. An optional fee can be applied.
- 🏪 **Shop** – admins add items or roles with a price; members buy them with `!buy`.
- 🎒 **Inventory** – members can check what they own.
- 📜 **Transaction log** – admins can view recent payments with `!paylog`.
- 💾 **Persistent** – all data is saved automatically to `shop_data.json`

## 📋 Command Reference

Default prefix is `!` — change it via `COMMAND_PREFIX` in your `.env`.

### 👥 For Everyone

| Command                | What it does                                       |
| ---------------------- | -------------------------------------------------- |
| `!balance [@user]`     | Check your balance — or peek at someone else's. 💰 |
| `!daily`               | Claim your daily reward (once every 24 hours). 🎁  |
| `!pay @user <amount>`  | Send some of your coins to another member. 💸      |
| `!shop`                | Browse all items and roles currently for sale. 🛍️  |
| `!buy <id>`            | Purchase a listing by its ID.                      |
| `!inventory [@user]`   | View your (or someone else's) item collection. 📦  |
| `!leaderboard [count]` | See the top earners (default: top 10). 🏅          |

### 👑 For Admins & Shop Managers

| Command                                 | What it does                                              |
| --------------------------------------- | --------------------------------------------------------- |
| `!additem "Name" <price> [description]` | Add a new item to the shop.                               |
| `!addrole @Role <price>`                | Add a Discord role to the shop.                           |
| `!removelisting <id>`                   | Remove a shop listing.                                    |
| `!givecoins @user <amount>`             | Add (or remove, with a negative number) coins for a user. |
| `!paylog [count]`                       | View the most recent payments between users. 📜           |

Who's an admin? Server members with the **Administrator** permission, or anyone with the role name defined in `SHOP_ADMIN_ROLE_NAME`.

## 🔄 How Purchases Work

1. User runs `!shop` to see available listings with IDs and prices.
2. User runs `!buy 3` (for example).
3. The bot checks their balance:
   - **Role listing** → role is assigned instantly. 👑
   - **Item listing** → price is deducted, item is added to their `!inventory`. 📦
4. Insufficient funds? The bot tells them politely instead of charging anything. 😅

## 💸 How Payments Work

1. User runs `!pay @friend 50`.
2. The bot checks: is the amount at least `PAY_MIN_AMOUNT`? Are they paying themselves? Do they have enough?
3. If everything checks out, the amount (minus an optional `PAY_FEE_PERCENT` fee) moves from sender to receiver, and the transfer is logged.
4. Admins can review the full history anytime with `!paylog`.

The core transfer logic lives in a single function, `transfer_coins()`, kept separate from Discord-specific code — this is what makes it possible to test the payment math automatically (see **Testing** below) without needing a live bot connection.

## 💾 Data Storage

Everything is stored in a single JSON file (`shop_data.json` by default), created automatically on first run:

```json
{
  "balances": { "123456789": 1500 },
  "inventory": { "123456789": { "Sword": 2, "Shield": 1 } },
  "last_daily": { "123456789": "2026-07-12T10:30:00+00:00" },
  "shop": {
    "next_id": 3,
    "listings": {
      "1": {
        "name": "Sword",
        "price": 100,
        "type": "item",
        "description": "A sharp blade"
      },
      "2": {
        "name": "VIP",
        "price": 500,
        "type": "role",
        "role_id": 9876543210
      }
    }
  },
  "transactions": [
    {
      "from": "123456789",
      "to": "987654321",
      "amount": 50,
      "fee": 0,
      "timestamp": "2026-07-12T11:00:00+00:00"
    }
  ]
}
```

## 🎯 Configuration Cheat Sheet

| Variable                          | Required | Default          | Description                                    |
| --------------------------------- | -------- | ---------------- | ---------------------------------------------- |
| `SHOP_BOT_TOKEN`                  | ✅       | –                | Your bot token.                                |
| `COMMAND_PREFIX`                  | ❌       | `!`              | Command prefix (`!`, `?`, etc.).               |
| `CURRENCY_NAME`                   | ❌       | `Coins`          | Display name for currency.                     |
| `CURRENCY_SYMBOL`                 | ❌       | 🪙               | Emoji shown next to balances.                  |
| `CHAT_EARN_MIN` / `CHAT_EARN_MAX` | ❌       | 1 / 5            | Random range earned per message.               |
| `CHAT_EARN_COOLDOWN_SECONDS`      | ❌       | 60               | Seconds between chat payouts per user.         |
| `DAILY_AMOUNT`                    | ❌       | 100              | Coins granted by `!daily`.                     |
| `SHOP_DATA_FILE`                  | ❌       | `shop_data.json` | File path for storage.                         |
| `SHOP_ADMIN_ROLE_NAME`            | ❌       | –                | Role name allowed to manage the shop.          |
| `PAY_FEE_PERCENT`                 | ❌       | 0                | Percentage fee taken on every `!pay` transfer. |
| `PAY_MIN_AMOUNT`                  | ❌       | 1                | Smallest amount allowed in a single payment.   |

⚠️ **Never commit your `.env` file.** Add it to `.gitignore` (already included in this repo).

## ✅ Testing

The core balance and payment logic has an automated test suite that runs without needing a live Discord connection:

```bash
python -m unittest test_shop_logic.py -v
```

This checks things like: does a payment actually move the coins, is insufficient balance correctly rejected, is self-payment blocked, does the fee math come out right, and does data survive a restart. All tests should report `ok`, ending in `OK`.

For a full end-to-end check, also run the bot for real (`python main.py`) and try each command in a private test server.

## ⚠️ Known Limitations

| Issue                                                        | Workaround                                                             |
| ------------------------------------------------------------ | ---------------------------------------------------------------------- |
| Chat-earning cooldowns are in-memory → reset on bot restart. | Not a data-loss issue; users can earn slightly sooner after a restart. |
| No refunds — purchases and payments are final.               | Use `!givecoins` to manually correct balances if needed.               |
| No sharding support.                                         | Designed for single-instance, single-or-few-server use.                |

## 🤝 Contributing

Got ideas? Found a bug? Open an issue or submit a pull request.

1. Fork the repo 🍴
2. Create your feature branch: `git checkout -b feature/amazing`
3. Commit your changes: `git commit -m 'Add amazing feature'`
4. Push: `git push origin feature/amazing`
5. Open a PR 🚀

## 📄 License

This project is licensed under the [MIT License](./LICENSE) — use it, modify it, and share it freely.

## 🙌 Support

If this bot helped your server, give it a ⭐ on GitHub! For questions, reach out via Issues.

Happy shopping! 🛒✨
