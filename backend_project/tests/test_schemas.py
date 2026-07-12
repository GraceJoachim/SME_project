import unittest

from schemas import TransactionCreate


class TransactionCreateTests(unittest.TestCase):
    def test_transaction_create_accepts_blank_amount_and_date(self):
        payload = TransactionCreate(
            counterparty="Test Buyer",
            amount="",
            paymentDate="",
            orderType="Distributor",
        )

        self.assertEqual(payload.amount, 0.0)
        self.assertIsNone(payload.paymentDate)


if __name__ == "__main__":
    unittest.main()
