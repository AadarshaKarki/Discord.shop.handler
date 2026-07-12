🏪 Discord Shop Bot

https://img.shields.io/badge/Python-3.10%252B-blue?logo=python
https://img.shields.io/badge/discord.py-2.0%252B-5865F2?logo=discord
https://img.shields.io/badge/License-MIT-green
https://img.shields.io/badge/Status-Active-success

    A complete economy & shop system for your Discord server – members earn virtual currency by chatting, claim daily rewards, and spend it all in a fully customizable shop. No coding required – just configure and run! 🚀

✨ Features at a Glance
Feature	Description
💬 Chat Earning	Earn random coins just by being active in your server (with anti-spam cooldown).
📅 Daily Rewards	Claim a fixed bonus every 24 hours with !daily.
🛒 Custom Shop	Admins can list items (tracked in inventory) or Discord roles (auto-assigned on purchase).
👑 Role Purchases	Buy a role listing → bot instantly grants it to you.
📦 Item Purchases	Buy an item → it's added to your personal !inventory.
🏆 Leaderboard	See who's the richest in the server!
💾 Persistent Storage	All data saved to a JSON file – survives bot restarts.
⚙️ Fully Configurable	Currency name, earn rates, cooldowns, and more via .env.
🛠️ Requirements

    Python 3.10+

    A Discord Bot Application (create one here)

    Enable these intents in the Developer Portal (under your bot's settings):

        ✅ Message Content Intent

        ✅ Server Members Intent (needed to assign roles)

    Make sure your bot's role is positioned above any roles you plan to sell!

🚀 Quick Start
1️⃣ Clone & Install
bash

git clone https://github.com/AadarshaKarki/Discord.shop.handler.git
cd discord-shop-bot
pip install discord.py python-dotenv

2️⃣ Configure

Copy the example environment file and edit it:
bash

cp .env.shop.example .env

Open .env and fill in your details:
env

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

3️⃣ Run
bash

python shop_bot.py

🎉 Your bot is now live!
📋 Command Reference

    Default prefix is ! – change it via COMMAND_PREFIX in your .env.

👥 For Everyone
Command	What it does
!balance [@user]	Check your balance – or peek at someone else's! 💰
!daily	Claim your daily reward (once every 24 hours). 🎁
!shop	Browse all items and roles currently for sale. 🛍️
!buy <id>	Purchase a listing by its ID.
!inventory [@user]	View your (or someone else's) item collection. 📦
!leaderboard [count]	See the top earners (default: top 10). 🏅
👑 For Admins & Shop Managers
Command	What it does
!additem "Name" <price> [description]	Add a new item to the shop.
!addrole @Role <price>	Add a Discord role to the shop.
!removelisting <id>	Remove a shop listing.
!givecoins @user <amount>	Add (or remove, with a negative number) coins for a user.

    Who's an admin? Server members with the Administrator permission, OR anyone with the role name defined in SHOP_ADMIN_ROLE_NAME.

🔄 How Purchases Work

    User runs !shop to see available listings with IDs and prices.

    User runs !buy 3 (for example).

    The bot checks their balance:

        Role listing → Role is assigned instantly! 👑

        Item listing → Price is deducted, item is added to their !inventory. 📦

    Insufficient funds? The bot will tell you politely. 😅

💾 Data Storage

Everything is stored in a single JSON file (shop_data.json by default). It's created automatically on first run.
json

{
  "balances": { "123456789": 1500 },
  "inventory": { "123456789": { "Sword": 2, "Shield": 1 } },
  "last_daily": { "123456789": "2026-07-12T10:30:00" },
  "shop": {
    "next_id": 3,
    "listings": {
      "1": { "name": "Sword", "price": 100, "type": "item", "description": "A sharp blade" },
      "2": { "name": "VIP", "price": 500, "type": "role", "role_id": 9876543210 }
    }
  }
}

🎯 Configuration Cheat Sheet
Variable	Required	Default	Description
SHOP_BOT_TOKEN	✅	–	Your bot token.
COMMAND_PREFIX	❌	!	Command prefix (!, ?, etc.).
CURRENCY_NAME	❌	Coins	Display name for currency.
CURRENCY_SYMBOL	❌	🪙	Emoji shown next to balances.
CHAT_EARN_MIN / MAX	❌	1 / 5	Random range per message.
CHAT_EARN_COOLDOWN	❌	60	Seconds between payouts per user.
DAILY_AMOUNT	❌	100	Coins granted by !daily.
SHOP_DATA_FILE	❌	shop_data.json	File path for storage.
SHOP_ADMIN_ROLE_NAME	❌	–	Role name allowed to manage shop.
⚠️ Known Limitations
Issue	Workaround
Chat cooldowns are in-memory → reset on bot restart.	Not a data-loss issue; users can earn slightly sooner.
No refunds – purchases are final.	Use !givecoins to manually adjust balances.
No sharding support.	Designed for single-instance servers.
🤝 Contributing

Got ideas? Found a bug?
Feel free to open an issue or submit a pull request!

    Fork the repo 🍴

    Create your feature branch (git checkout -b feature/amazing)

    Commit your changes (git commit -m 'Add amazing feature')

    Push (git push origin feature/amazing)

    Open a PR 🚀

📄 License

This project is licensed under the MIT License – use it, modify it, and share it freely! 🎉
🙌 Support

If this bot helped your server, give it a ⭐ on GitHub!
For questions, reach out via Issues.

Happy shopping! 🛒✨
