import unittest

import main


class SmeDashboardPayloadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        main.startup()

    def test_sme_overview_returns_frontend_shape(self):
        payload = main.sme_overview_endpoint(x_user_email='grace@gracesupplyhub.co.tz')

        self.assertIn('ownerName', payload)
        self.assertIn('riskLevel', payload)
        self.assertIn('eligibility', payload)
        self.assertIn('metrics', payload)
        self.assertIn('transactionTrend', payload)
        self.assertIn('paymentBehavior', payload)
        self.assertIn('aiInsights', payload)

    def test_sme_eligibility_returns_loan_ui_shape(self):
        payload = main.sme_eligibility_endpoint(x_user_email='grace@gracesupplyhub.co.tz')

        self.assertIn('status', payload)
        self.assertIn('amount', payload)
        self.assertIn('confidence', payload)
        self.assertIn('checklist', payload)
        self.assertIn('offers', payload)


if __name__ == '__main__':
    unittest.main()
