
import unittest

from tools import lookup_order_status

from tools import classify_ticket_category

from tools import check_refund_eligibility


class TestLookupOrderStatus(unittest.TestCase):

    def test_valid_order(self):
        result = lookup_order_status("A123")

        self.assertTrue(result["success"])
        self.assertEqual(result["details"]["status"], "Shipped")
        self.assertEqual(result["details"]["product"], "Laptop")

    def test_unknown_order(self):
        result = lookup_order_status("A999")

        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "Order not found.")

    def test_lowercase_order_id(self):
        result = lookup_order_status("a123")

        self.assertTrue(result["success"])

    def test_order_id_with_spaces(self):
        result = lookup_order_status(" A123 ")

        self.assertTrue(result["success"])

    def test_empty_order_id(self):
        result = lookup_order_status("")

        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "Order ID cannot be empty.")

    def test_whitespace_order_id(self):
        result = lookup_order_status("   ")

        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "Order ID cannot be empty.")

    def test_invalid_format(self):
        result = lookup_order_status("XYZ")

        self.assertFalse(result["success"])
        self.assertIn("Invalid order ID format", result["error"])

    def test_none_input(self):
        result = lookup_order_status(None)

        self.assertFalse(result["success"])

    def test_integer_input(self):
        result = lookup_order_status(123)

        self.assertFalse(result["success"])


class TestRefundEligibility(unittest.TestCase):

    def test_delivered_order_eligible(self):
        result = check_refund_eligibility("A125")
        self.assertTrue(result["success"])
        self.assertTrue(result["eligible"])

    def test_shipped_order_not_eligible(self):
        result = check_refund_eligibility("A123")
        self.assertTrue(result["success"])
        self.assertFalse(result["eligible"])

    def test_processing_order_not_eligible(self):
        result = check_refund_eligibility("A124")
        self.assertTrue(result["success"])
        self.assertFalse(result["eligible"])

    def test_unknown_order(self):
        result = check_refund_eligibility("A999")
        self.assertFalse(result["success"])

    def test_empty_order_id(self):
        result = check_refund_eligibility("")
        self.assertFalse(result["success"])

    def test_integer_order_id(self):
        result = check_refund_eligibility(123)
        self.assertFalse(result["success"])

class TestClassifyTicketCategory(unittest.TestCase):

    def test_bug_category(self):
        result = classify_ticket_category("My application crashes")
        self.assertEqual(result["category"], "bug")

    def test_billing_category(self):
        result = classify_ticket_category("I want a refund")
        self.assertEqual(result["category"], "billing")

    def test_shipping_category(self):
        result = classify_ticket_category("My package has not arrived")
        self.assertEqual(result["category"], "shipping")

    def test_other_category(self):
        result = classify_ticket_category("Please check my account")
        self.assertEqual(result["category"], "other")

    def test_billing_priority_over_shipping(self):
        result = classify_ticket_category(
            "My order was delivered but I want a refund"
        )
        self.assertEqual(result["category"], "billing")
if __name__ == "__main__":
    unittest.main()
