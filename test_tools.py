
import unittest

from tools import lookup_order_status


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


if __name__ == "__main__":
    unittest.main()
