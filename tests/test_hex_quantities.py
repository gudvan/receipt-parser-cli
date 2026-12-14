import unittest

from receipt_parser.core import normalize_receipt


class HexQuantityTest(unittest.TestCase):
    def test_uppercase_prefix(self):
        item = normalize_receipt({"gasUsed": "0X1E8480"})
        self.assertEqual(item["gas_used"], 2000000)

    def test_whitespace_trimmed(self):
        item = normalize_receipt({"gasUsed": "  0x10  "})
        self.assertEqual(item["gas_used"], 16)

    def test_non_numeric_string_rejected(self):
        with self.assertRaises(ValueError):
            normalize_receipt({"gasUsed": "gas"})
