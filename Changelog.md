🛠️ Shop Bot Update — What's New?

I've given the bot a thorough check-up to make it safer, more reliable, and easier to use. Here's a plain‑English summary of everything that's changed.
✅ What's Fixed

No more losing coins on failed purchases
If you buy a role and the bot can't assign it (maybe it was deleted, or the bot lacks permissions), your coins are now safe. The bot charges you after it successfully gives you the role or item, not before. If anything goes wrong, you see a clear error and keep your money.

The bot no longer crashes in DMs
The !paylog command wasn't protected from being used in direct messages, which could cause a confusing crash. It now works only in a server, with a proper error message if you try it elsewhere.

Fees can't accidentally steal coins
The fee percentage setting (PAY_FEE_PERCENT) is now kept between 0% and 100%. Before, if someone accidentally set it higher than 100%, a payment could actually reduce the receiver's balance instead of giving them coins. That's fixed.

Data file won't get corrupted
If the bot is stopped or crashes while saving shop data, your shop_data.json file stays intact. It now writes to a temporary file first and swaps it in only when the write is complete.

Names can't trigger pings
Item names, descriptions, and role names can't be used to ping @everyone or @here anymore. The bot automatically strips those pings from all messages it sends, so no one can abuse the shop to spam the server.

Long descriptions won't break the shop
If an admin adds a very long description to a shop item, the bot used to crash when trying to display it. Now the description and other long texts are trimmed to fit Discord's limits, so the shop always loads correctly.

!givecoins no longer silently does nothing
Giving exactly 0 coins now shows an error message instead of pretending it worked but changing nothing.

Start‑up failure now makes sense
If the bot token is missing from the .env file, the bot now stops with a clear message telling you what's wrong, instead of a confusing network error.
🔄 What's Changed

Fewer slow API calls
The !leaderboard and !paylog commands are faster now. They check the bot's memory for user names before calling Discord's servers, so they're less likely to hit rate limits.

Built‑in spam protection
Commands like !pay, !buy, and !daily now have cooldowns. You'll see a friendly message if you use them too quickly, preventing accidental spam or abuse.

Commands are case‑insensitive
You can now type !BALANCE, !Balance, or !balance and it will all work the same. No need to worry about capital letters.

Audit trail for roles and items
When the bot gives out a role or adds an item to your inventory, it logs the reason in Discord's audit log. This makes it easier for moderators to track what's happening.
➕ What's Added

Template .env.example file
A safe example environment file is now included so you can easily set up the bot without guessing which variables are needed. Real secrets are never included.

.gitignore file
Sensitive files like your real .env, the shop_data.json, and temporary save backups are automatically excluded if you publish the code publicly. (But if you've already committed them, check the security notes below.)

requirements.txt
A list of the Python libraries the bot needs is now included, so installing the bot is a one‑command process.
🔒 Security Notes

    If you ever uploaded a real .env or shop_data.json to a public repository, adding .gitignore doesn't remove them from history. Rotate your bot token and clean up the repository history before making it public.

    shop_data.json contains balances and transaction logs tied to Discord IDs. Treat it as personal data, not just configuration — don't share it publicly.

⚠️ Things We're Keeping an Eye On

    Admin role by name — the bot looks for the shop admin role by name (set with SHOP_ADMIN_ROLE_NAME). If that role is renamed, the setting silently stops working. If this bothers you, we may switch to using a role ID in a future update.

    Memory usage over time — the bot keeps a small lock for each user who uses a guarded command. Over many months with thousands of users, this could slowly use a bit more memory. It's not a real problem for most servers, but we're aware.

    Shop editing races — if two admins add or remove shop items at the exact same moment, there's a tiny chance of a rare glitch. This is low risk and will be addressed if needed.

    ## v1.1.0 (2026-07-17)

### Bug Fixes

- Fixed wrong error message when using guild‑only commands in DMs.  
  They now correctly show "This command only works inside a server, not in DMs."
- `!givecoins` no longer accepts negative amounts – only positive values are allowed.
- Buying a role now safely handles any unexpected error during role assignment.  
  The user is never charged if the role can't be granted.
- The shop command now shows the `"Buy with: !buy <id>"` footer on every page,  
  not just the last one.
- Added a 3‑second cooldown to `additem`, `addrole`, and `removelisting` to prevent accidental spam.

## [1.1.1] – 2026-07-18

### 🔧 Fixed

- `resolve_user()` now catches the specific `discord.errors.NotFound` exception instead of a bare `Exception`, improving error handling.
- The `buy` command now handles `discord.Forbidden` separately when the bot lacks permission to assign a role, giving a clearer error message.
- `addrole` now checks for **duplicate role IDs** in addition to duplicate names, preventing the same role from being added to the shop twice.

### ✨ Added

- Built‑in `!help` command that displays all available commands and their usage. Great for beginners.
- Startup warning when the `message_content` intent is not enabled – helps users diagnose issues quickly.

### 🧹 Improved

- Minor code comments and formatting were cleaned up for better readability.
- Error messages are slightly more consistent across commands

## [1.1.2] – 2026-07-19

### 🔧 Fixed

- `resolve_user()` now catches the specific `discord.errors.NotFound` exception instead of a bare `Exception`, making error handling more precise.
- The `buy` command now handles `discord.Forbidden` separately when the bot lacks permission to assign a role, giving a clearer error message instead of a generic failure.
- `addrole` now checks for duplicate **role IDs** in addition to duplicate names, preventing the same role from being added to the shop twice.

## [1.1.3] – 2026-07-20

### 🔧 Fixed

- All file reading/writing now uses `encoding="utf-8"` so emojis in `shop_data.json` work correctly on every operating system.
- Environment variables like `DAILY_AMOUNT` now produce a clear, friendly error if they contain text instead of a number, instead of crashing silently.
- The `!givecoins` admin command now uses a per‑user lock, matching the safety of other balance‑changing commands.

### 🧹 Improved

- Even friendlier startup messages when a `.env` value is misconfigured.

## [1.2.0] – 2026-07-21

### ⚡ Refactored

- Reduced total code lines by ~25% while preserving every feature.
- Simplified balance / shop logic without removing any checks or locks.
- Merged repetitive patterns (e.g., environment validation, error messages) into helper functions.

### 🧹 Improved

- Cleaner, more readable structure – still beginner-friendly but less verbose.
- `resolve_user` now uses a one-liner fallback chain.
- Cooldown, lock, and permission logic remained untouched for safety.

### 🔧 Fixed (carried from v1.1.3)

- All file operations use UTF-8 encoding.
- Invalid `.env` values now give clear, immediate errors.
- `givecoins` now uses a user lock, matching other balance commands.

## [1.3.0] – 2026-07-22

### ⚡ Optimised

- Reduced code size by ~35% from v1.2.0 (now ~380 lines) while preserving every feature, lock, and check.
- Simplified variable names and inline embed creation for readability.

### 🔧 Fixed & Improved (cumulative)

- All file operations use UTF-8 encoding for cross‑platform emoji support.
- Environment variables gracefully exit with a clear message if misconfigured.
- `!givecoins` now uses a user lock, matching other balance commands.
- Shop continuation pages now show the buy footer consistently.
- Built‑in `!help` command with a small cooldown.

---

You're all set! If you run into anything unusual, please let us know. Happy shopping 🛒
