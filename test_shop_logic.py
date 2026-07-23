import unittest
import os
import tempfile
import importlib


class ShopLogicTests(unittest.TestCase):

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        os.environ['SHOP_DATA_FILE'] = os.path.join(self.tmp_dir.name, 'test_shop_data.json')
        os.environ['SHOP_BOT_TOKEN'] = 'test-token-not-real'

        import main as shop_bot
        importlib.reload(shop_bot)
        self.bot = shop_bot
        self.bot.shop_data = self.bot.default_data()

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_new_user_has_zero_balance(self):
        self.assertEqual(self.bot.get_balance("111"), 0)

    def test_add_balance_increases_correctly(self):
        self.bot.add_balance("111", 100)
        self.assertEqual(self.bot.get_balance("111"), 100)

    def test_add_balance_can_go_negative_for_admin_use(self):
        self.bot.add_balance("111", -50)
        self.assertEqual(self.bot.get_balance("111"), -50)

    def test_successful_payment_moves_coins(self):
        self.bot.add_balance("sender", 200)
        success, result = self.bot.transfer("sender", "receiver", 50, fee_pct=0)

        self.assertTrue(success)
        self.assertEqual(result, 50)
        self.assertEqual(self.bot.get_balance("sender"), 150)
        self.assertEqual(self.bot.get_balance("receiver"), 50)

    def test_payment_fails_with_insufficient_funds(self):
        self.bot.add_balance("sender", 10)
        success, result = self.bot.transfer("sender", "receiver", 50, fee_pct=0)

        self.assertFalse(success)
        self.assertIn("Insufficient", result)
        self.assertEqual(self.bot.get_balance("sender"), 10)
        self.assertEqual(self.bot.get_balance("receiver"), 0)

    def test_cannot_pay_yourself(self):
        self.bot.add_balance("me", 100)
        success, result = self.bot.transfer("me", "me", 10, fee_pct=0)

        self.assertFalse(success)
        self.assertIn("yourself", result)
        self.assertEqual(self.bot.get_balance("me"), 100)

    def test_payment_below_minimum_is_rejected(self):
        self.bot.PAY_MIN_AMOUNT = 10
        self.bot.add_balance("sender", 100)
        success, result = self.bot.transfer("sender", "receiver", 5, fee_pct=0)

        self.assertFalse(success)
        self.assertIn("Min payment", result)

    def test_payment_fee_is_deducted_correctly(self):
        self.bot.add_balance("sender", 100)
        success, result = self.bot.transfer("sender", "receiver", 100, fee_pct=10)

        self.assertTrue(success)
        self.assertEqual(result, 90)
        self.assertEqual(self.bot.get_balance("sender"), 0)
        self.assertEqual(self.bot.get_balance("receiver"), 90)

    def test_payment_is_logged_in_transaction_history(self):
        self.bot.add_balance("sender", 100)
        self.bot.transfer("sender", "receiver", 25, fee_pct=0)

        self.assertEqual(len(self.bot.shop_data["transactions"]), 1)
        tx = self.bot.shop_data["transactions"][0]
        self.assertEqual(tx["from"], "sender")
        self.assertEqual(tx["to"], "receiver")
        self.assertEqual(tx["amount"], 25)

    def test_data_survives_a_reload(self):
        self.bot.add_balance("111", 500)
        importlib.reload(self.bot)
        self.assertEqual(self.bot.get_balance("111"), 500)


    def test_negative_payment_amount_is_rejected(self):
        self.bot.add_balance("sender", 100)
        self.bot.PAY_MIN_AMOUNT = -100  
        success, result = self.bot.transfer("sender", "receiver", -50, fee_pct=0)

        self.assertFalse(success)
        self.assertEqual(self.bot.get_balance("sender"), 100)
        self.assertEqual(self.bot.get_balance("receiver"), 0)

    def test_zero_payment_amount_is_rejected(self):
        self.bot.add_balance("sender", 100)
        success, result = self.bot.transfer("sender", "receiver", 0, fee_pct=0)
        self.assertFalse(success)

    def test_transfer_never_creates_coins_out_of_thin_air(self):
        self.bot.add_balance("sender", 300)
        self.bot.add_balance("receiver", 50)
        total_before = self.bot.get_balance("sender") + self.bot.get_balance("receiver")

        self.bot.transfer("sender", "receiver", 100, fee_pct=0)

        total_after = self.bot.get_balance("sender") + self.bot.get_balance("receiver")
        self.assertEqual(total_before, total_after)


if __name__ == '__main__':
    unittest.main()