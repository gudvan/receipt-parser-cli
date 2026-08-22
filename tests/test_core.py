import json
import tempfile
import unittest
from pathlib import Path

from receipt_parser.core import (
    ReceiptError,
    aggregate,
    filter_receipts,
    load_receipts,
    normalize_receipt,
)


class NormalizeTest(unittest.TestCase):
    def test_hex_gas_and_logs(self):
        item = normalize_receipt(
            {
                "transactionHash": "0xABC",
                "gasUsed": "0x5208",
                "logs": [{"a": 1}, {"b": 2}],
            }
        )
        self.assertEqual(item["gas_used"], 21000)
        self.assertEqual(item["log_count"], 2)
        self.assertEqual(item["transaction_hash"], "0xabc")
        self.assertFalse(item["failed"])

    def test_snake_case_failure(self):
        item = normalize_receipt(
            {"transaction_hash": "0x01", "status": "0x0", "gas_used": 9000}
        )
        self.assertTrue(item["failed"])
        self.assertEqual(item["log_count"], 0)

    def test_missing_gas_defaults_to_zero(self):
        self.assertEqual(normalize_receipt({})["gas_used"], 0)

    def test_boolean_gas_rejected(self):
        with self.assertRaises(ReceiptError):
            normalize_receipt({"gasUsed": True})

    def test_negative_gas_rejected(self):
        with self.assertRaises(ReceiptError):
            normalize_receipt({"gasUsed": -1})

    def test_logs_must_be_list(self):
        with self.assertRaises(ReceiptError):
            normalize_receipt({"logs": "nope"})


class LoadTest(unittest.TestCase):
    def test_wrapped_payload(self):
        payload = {
            "receipts": [
                {"gasUsed": 100, "status": 1},
                {"gasUsed": 200, "status": 0},
            ]
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "receipts.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            items = load_receipts(path)
        self.assertEqual([item["gas_used"] for item in items], [100, 200])

    def test_invalid_json_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "broken.json"
            path.write_text("{", encoding="utf-8")
            with self.assertRaises(ReceiptError):
                load_receipts(path)


class AggregateTest(unittest.TestCase):
    def test_totals(self):
        items = [
            normalize_receipt({"gasUsed": 100, "status": 1, "logs": [1]}),
            normalize_receipt({"gasUsed": 50, "status": 0}),
        ]
        totals = aggregate(items)
        self.assertEqual(
            totals,
            {"receipts": 2, "failed": 1, "gas_used": 150, "logs": 1},
        )

    def test_failed_only_filter(self):
        items = [normalize_receipt({"status": 1}), normalize_receipt({"status": 0})]
        self.assertEqual(len(filter_receipts(items, failed_only=True)), 1)
        self.assertEqual(len(filter_receipts(items)), 2)
