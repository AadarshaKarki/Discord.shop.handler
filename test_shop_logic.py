import unittest
import os
import tempfile
import importlib


class ShopLogicTests(unittest.TestCase):

    def setUp(self):
       
        self.tmp_dir = tempfile.TemporaryDirectory()
        os.environ['SHOP_DATA_FILE'] = os.path.join(self.tmp_dir.name, 'test_shop_data.json')
        os.environ['SHOP_BOT_TOKEN'] = 'test-token-not-real'  # avoids "Your token" default noise

        import main as shop_bot 
        importlib.reload(shop_bot)
        self.shop_bot = shop_bot
        self.shop_bot.shop_data = self.shop_bot.default_data()

    def tearDown(self):
        self.tmp_dir.cleanup()



    def test_new_user_has_zero_balance(self):
        self.assertEqual(self.shop_bot.get_balance("111"), 0)

    def test_add_balance_increases_correctly(self):
        self.shop_bot.add_balance("111", 100)
        self.assertEqual(self.shop_bot.get_balance("111"), 100)

    def test_add_balance_can_go_negative_for_admin_use(self):
        
        self.shop_bot.add_balance("111", -50)
        self.assertEqual(self.shop_bot.get_balance("111"), -50)

    

    def test_successful_payment_moves_coins(self):
        self.shop_bot.add_balance("sender", 200)
        success, result = self.shop_bot.transfer_coins("sender", "receiver", 50)

        self.assertTrue(success)
        self.assertEqual(result, 50)  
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
        self.assertEqual(self.shop_bot.get_balance("me"), 100)  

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
        self.assertEqual(result, 90)  
        self.assertEqual(self.shop_bot.get_balance("sender"), 0)   
        self.assertEqual(self.shop_bot.get_balance("receiver"), 90)

    def test_payment_is_logged_in_transaction_history(self):
        self.shop_bot.add_balance("sender", 100)
        self.shop_bot.transfer_coins("sender", "receiver", 25)

        self.assertEqual(len(self.shop_bot.shop_data["transactions"]), 1)
        tx = self.shop_bot.shop_data["transactions"][0]
        self.assertEqual(tx["from"], "sender")
        self.assertEqual(tx["to"], "receiver")
        self.assertEqual(tx["amount"], 25)


    def test_data_survives_a_reload(self):
        self.shop_bot.add_balance("111", 500)
        importlib.reload(self.shop_bot)
        self.assertEqual(self.shop_bot.get_balance("111"), 500)


    def test_negative_payment_amount_is_rejected(self):
        """
        Vulnerability: transfer_coins() previously had no floor check other
        than PAY_MIN_AMOUNT, which an admin could misconfigure to 0 or
        negative in .env and reopen this hole. Now amount <= 0 is always
        rejected inside the function itself, regardless of PAY_MIN_AMOUNT.
        """
        self.shop_bot.add_balance("sender", 100)
        self.shop_bot.PAY_MIN_AMOUNT = -100  

        success, result = self.shop_bot.transfer_coins("sender", "receiver", -50)

        self.assertFalse(success)
        self.assertEqual(self.shop_bot.get_balance("sender"), 100)     
        self.assertEqual(self.shop_bot.get_balance("receiver"), 0)     

    def test_zero_payment_amount_is_rejected(self):
        self.shop_bot.add_balance("sender", 100)
        success, result = self.shop_bot.transfer_coins("sender", "receiver", 0)
        self.assertFalse(success)

    def test_transfer_never_creates_coins_out_of_thin_air(self):
        """
        Sanity check: total coins in the system before and after any
        transfer (successful or not) must be conserved. A payment can only
        move existing coins around, never create new ones.
        """
        self.shop_bot.add_balance("sender", 300)
        self.shop_bot.add_balance("receiver", 50)
        total_before = self.shop_bot.get_balance("sender") + self.shop_bot.get_balance("receiver")

        self.shop_bot.transfer_coins("sender", "receiver", 100)

        total_after = self.shop_bot.get_balance("sender") + self.shop_bot.get_balance("receiver")
        self.assertEqual(total_before, total_after)


if __name__ == '__main__':
    unittest.main()