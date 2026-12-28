"""Unit tests for scripts/export_web_data.py."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import export_web_data  # noqa: E402
from common import canonical_accent_ids  # noqa: E402


class TestExportWebData(unittest.TestCase):
    def test_encode_accent_mask(self) -> None:
        ids = canonical_accent_ids()
        self.assertEqual(export_web_data.encode_accent_mask("all", ids), (1 << len(ids)) - 1)
        self.assertEqual(export_web_data.encode_accent_mask("dieziu", ids), 1)
        self.assertEqual(export_web_data.encode_accent_mask("dieziu,tenghai", ids), 0b000101)
        self.assertEqual(export_web_data.encode_accent_mask("all,-dioion", ids), 0b011111)

    def test_export_web_data_produces_valid_payloads(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "data"
            meta_path, lex_path = export_web_data.export_web_data(
                output_dir=out_dir, version="v0.1.0-test"
            )
            self.assertTrue(meta_path.exists())
            self.assertTrue(lex_path.exists())

            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            lex = json.loads(lex_path.read_text(encoding="utf-8"))

            self.assertEqual(meta["version"], "v0.1.0-test")
            self.assertEqual(len(meta["accents"]), 6)
            self.assertEqual(len(meta["frontends"]), 4)
            self.assertEqual(len(meta["layers"]), 8)

            self.assertEqual(lex["schema"], "pengim-web-lexicon-v1")
            self.assertEqual(len(lex["accents"]), 6)
            self.assertEqual(
                len(lex["chars"]), meta["metrics"]["totals"]["canonical_char_rows"]
            )
            self.assertEqual(
                len(lex["phrases"]), meta["metrics"]["totals"]["canonical_phrase_rows"]
            )

            # Verify common everyday character ranks higher than rare char on same reading
            ziah_rows = [r for r in lex["chars"] if r[1] == "ziah8"]
            ziah_by_char = {r[0]: r[3] for r in ziah_rows}
            self.assertIn("食", ziah_by_char)
            self.assertEqual(
                max(ziah_by_char, key=lambda c: ziah_by_char[c]),
                "食",
                "Everyday character '食' should rank #1 for ziah8",
            )


if __name__ == "__main__":
    unittest.main()
