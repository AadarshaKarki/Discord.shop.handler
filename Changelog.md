Discord Shop Bot (main.py)

[1.2.0] — Payment System

Added


!pay @user <amount> — send coins directly to another member.
!paylog [count] — admin command to view recent payment history.
transfer_coins() — core payment logic, deliberately separated from Discord-specific code so it can be unit tested without a live bot connection.
Optional transfer fee via PAY_FEE_PERCENT in .env (0 by default).
Minimum payment amount via PAY_MIN_AMOUNT in .env.
"transactions" array added to the JSON data schema to log every payment (sender, receiver, amount, fee, timestamp).
test_shop_logic.py — automated test suite (plain unittest, no extra install needed) covering balance logic and all payment scenarios: successful transfer, insufficient funds, self-payment block, minimum amount enforcement, fee calculation, transaction logging, and data persistence across restarts.


Fixed


(Issue #1) DM crash risk — !buy, !shop, !additem, !addrole, !removelisting, !givecoins, and the new !pay now have @commands.guild_only(). Previously, running any of these in a DM crashed the bot (e.g. AttributeError from ctx.guild.get_role(...) on a None guild).
(Issue #2) No startup confirmation — added an on_ready() handler that prints bot name, prefix, data file path, and connected server count to the console on launch.
No global error handler — added on_command_error() so invalid input (missing arguments, unknown members/roles, permission failures) returns a clear chat message instead of crashing or printing an unhandled traceback.
Redundant double save_data() call in !daily — add_balance() already persists internally; the extra call after it was removed.


[1.1.0] — Initial Shop/Economy Bot

Added


Passive currency earning from chatting, with per-user cooldown (CHAT_EARN_MIN/MAX, CHAT_EARN_COOLDOWN_SECONDS).
!daily — once-per-24-hours reward claim.
!shop — browse listings.
!buy <id> — purchase items or Discord roles.
!inventory — view owned items.
!leaderboard — top balances.
Admin commands: !additem, !addrole, !removelisting, !givecoins.
Persistent JSON storage (shop_data.json) for balances, inventory, daily-claim timestamps, and shop listings.
Fully configurable via .env: currency name/symbol, prefix, earn rates, daily amount, admin role name.



Discord DM Forwarding Bot (main.py / bot.py)

[2.1.0] — Configurability Pass

Added


All previously hardcoded values moved to .env: command prefix, star emoji, embed colors (per embed type), all bot-facing text/messages, data file path, cleanup interval.
Support for multiple monitored channels (ALLOWED_CHANNEL_IDS, comma-separated) instead of just one.
Feature toggles: FORWARD_ATTACHMENTS, ENABLE_AUTO_CLEANUP, SEND_STARTUP_DM.
Backward-compatible data loading for both the old single-channel key and the new multi-channel list.


[2.0.1] — Bug Fixes

Fixed


intents.private_messages is not a valid discord.Intents attribute (it uses __slots__) — this raised AttributeError at startup, before the bot could even connect. Corrected to intents.dm_messages.
Naive vs. timezone-aware datetime comparison — cleanup_old_messages() and list_messages() compared discord.Message.created_at (UTC-aware) against datetime.now() (naive), raising TypeError: can't compare offset-naive and offset-aware datetimes. This crashed the hourly auto-cleanup task and the !cleanup_now/!list_messages commands. Fixed by using datetime.now(timezone.utc) consistently, including the fallback branch in load_data().


Changed


Owner user object is now fetched once in on_ready() and cached, instead of being re-fetched via bot.fetch_user() on every incoming message.


[1.0.0] — Initial DM Forwarding Bot

Added


Forwards DMs and (optionally) messages from a single monitored server channel to the owner's DMs as rich embeds.
!reply <message_id> <text> — reply to a forwarded message from the owner's DMs.
⭐ reaction to mark a forwarded DM as important, protecting it from auto-cleanup.
Hourly auto-cleanup of messages older than a configurable retention period.
!list_messages, !save_message, !unsave_message, !cleanup_now, !set_channel, !remove_channel, !set_retention, !status, !invite commands.
Persistent JSON storage (data.json) surviving restarts.



Supporting files added along the way


README.md / README_shop_bot.md — setup and command documentation for each bot.
.env.example / .env.shop.example — documented, safe-to-share templates for all configuration variables.
LICENSE — MIT license.
requirements.txt — discord.py, python-dotenv.
.gitignore — excludes .env and generated data files (shop_data.json, data.json) from version control.
test_shop_logic.py — automated test coverage for the shop bot's payment/balance logic.