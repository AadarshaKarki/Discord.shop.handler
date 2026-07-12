"""
Tests for the shop bot's core money logic (balances, payments) — WITHOUT
needing a live Discord connection or bot token.

Why this works: transfer_coins(), get_balance(), and add_balance() in
shop_bot.py are plain Python functions that only touch the shop_data
dictionary and a JSON file. They don't call any Discord network APIs, so we
can import and test them directly.

Run with:
    python -m unittest test_shop_logic.py -v
"""

import unittest
import os
import tempfile
import importlib


class ShopLogicTests(unittest.TestCase):

    def setUp(self):
        """
        Runs before every single test. We point the bot at a throwaway
        temp file so tests never touch your real shop_data.json, and we
        reload the module fresh each time so leftover state from a
        previous test doesn't leak into the next one.
        """
        self.tmp_dir = tempfile.TemporaryDirectory()
        os.environ['SHOP_DATA_FILE'] = os.path.join(self.tmp_dir.name, 'test_shop_data.json')
        os.environ['SHOP_BOT_TOKEN'] = 'test-token-not-real'  # avoids "Your token" default noise

        # NOTE: imported as "main" here because that's the actual filename
        # in this repo (main.py). If you ever rename the bot script, update
        # this import to match.
        import main as shop_bot  # noqa: F401 (imported for reload below)
        importlib.reload(shop_bot)
        self.shop_bot = shop_bot
        self.shop_bot.shop_data = self.shop_bot.default_data()

    def tearDown(self):
        self.tmp_dir.cleanup()

    # ---------- balance basics ----------

    def test_new_user_has_zero_balance(self):
        self.assertEqual(self.shop_bot.get_balance("111"), 0)

    def test_add_balance_increases_correctly(self):
        self.shop_bot.add_balance("111", 100)
        self.assertEqual(self.shop_bot.get_balance("111"), 100)

    def test_add_balance_can_go_negative_for_admin_use(self):
        # givecoins is allowed to push a balance negative on purpose (admin correction)
        self.shop_bot.add_balance("111", -50)
        self.assertEqual(self.shop_bot.get_balance("111"), -50)

    # ---------- transfer_coins() : the new payment feature ----------

    def test_successful_payment_moves_coins(self):
        self.shop_bot.add_balance("sender", 200)
        success, result = self.shop_bot.transfer_coins("sender", "receiver", 50)

        self.assertTrue(success)
        self.assertEqual(result, 50)  # no fee configured by default
        self.assertEqual(self.shop_bot.get_balance("sender"), 150)
        self.assertEqual(self.shop_bot.get_balance("receiver"), 50)

    def test_payment_fails_with_insufficient_funds(self):
        self.shop_bot.add_balance("sender", 10)
        success, result = self.shop_bot.transfer_coins("sender", "receiver", 50)

        self.assertFalse(success)
        self.assertIn("Insufficient", result)
        # balances must be untouched on failure
        self.assertEqual(self.shop_bot.get_balance("sender"), 10)
        self.assertEqual(self.shop_bot.get_balance("receiver"), 0)

    def test_cannot_pay_yourself(self):
        self.shop_bot.add_balance("me", 100)
        success, result = self.shop_bot.transfer_coins("me", "me", 10)

        self.assertFalse(success)
        self.assertIn("yourself", result)
        self.assertEqual(self.shop_bot.get_balance("me"), 100)  # unchanged

    def test_payment_below_minimum_is_rejected(self):
        self.shop_bot.PAY_MIN_AMOUNT = 10
        self.shop_bot.add_balance("sender", 100)
        success, result = self.shop_bot.transfer_coins("sender", "receiver", 5)

        self.assertFalse(success)
        self.assertIn("Minimum", result)

    def test_payment_fee_is_deducted_correctly(self):
        self.shop_bot.add_balance("sender", 100)
        success, result = self.shop_bot.transfer_coins("sender", "receiver", 100, fee_percent=10)

        self.assertTrue(success)
        self.assertEqual(result, 90)  # receiver gets amount minus 10% fee
        self.assertEqual(self.shop_bot.get_balance("sender"), 0)   # sender still pays full 100
        self.assertEqual(self.shop_bot.get_balance("receiver"), 90)

    def test_payment_is_logged_in_transaction_history(self):
        self.shop_bot.add_balance("sender", 100)
        self.shop_bot.transfer_coins("sender", "receiver", 25)

        self.assertEqual(len(self.shop_bot.shop_data["transactions"]), 1)
        tx = self.shop_bot.shop_data["transactions"][0]
        self.assertEqual(tx["from"], "sender")
        self.assertEqual(tx["to"], "receiver")
        self.assertEqual(tx["amount"], 25)

    # ---------- data persistence ----------

    def test_data_survives_a_reload(self):
        self.shop_bot.add_balance("111", 500)
        # Simulate a bot restart by reloading the module fresh
        importlib.reload(self.shop_bot)
        self.assertEqual(self.shop_bot.get_balance("111"), 500)


if __name__ == '__main__':
    unittest.main()