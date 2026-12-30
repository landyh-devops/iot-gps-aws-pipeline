"""Tests locaux de la Lambda, sans AWS : DynamoDB est remplacé par une fausse table."""

import json
import os
import sys
import unittest
from decimal import Decimal

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lambda"))
from handler import lambda_handler, parse_message  # noqa: E402


class FakeTable:
    def __init__(self):
        self.items = []

    def put_item(self, Item):
        self.items.append(Item)


class TestHandler(unittest.TestCase):
    def setUp(self):
        path = os.path.join(os.path.dirname(__file__), "..", "events", "sample_event.json")
        with open(path, encoding="utf-8") as f:
            self.event = json.load(f)

    def test_message_valide(self):
        item = parse_message(self.event[0])
        self.assertEqual(item["device_id"], "352093080000001")
        self.assertEqual(item["latitude"], Decimal("-18.8792"))
        self.assertEqual(item["speed_kmh"], Decimal("42"))
        self.assertTrue(item["datetime_utc"].startswith("2026-01-01T00:00:00"))

    def test_latitude_hors_limites(self):
        with self.assertRaises(ValueError):
            parse_message(self.event[1])

    def test_champ_manquant(self):
        with self.assertRaises(ValueError):
            parse_message({"ident": "x", "timestamp": 1})

    def test_lot_de_messages(self):
        table = FakeTable()
        result = lambda_handler(self.event, table=table)
        self.assertEqual(result, {"saved": 1, "rejected": 1})
        self.assertEqual(len(table.items), 1)

    def test_message_seul(self):
        table = FakeTable()
        result = lambda_handler(self.event[0], table=table)
        self.assertEqual(result["saved"], 1)


if __name__ == "__main__":
    unittest.main()
