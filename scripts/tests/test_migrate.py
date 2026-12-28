"""Unit and integration tests for scripts/migrate_dieghv.py."""

from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from common import (
    CHAR_COLUMNS,
    CONFIG_DIR,
    PHRASE_COLUMNS,
    canonical_accent_ids,
    load_tsv,
)
import migrate_dieghv
from migrate_dieghv import migrate, parse_legacy_dict
from validate import validate_dataset


def _make_legacy_dict(name: str, body: str) -> str:
    return (
        "# Rime dictionary\n"
        "---\n"
        f"name: {name}\n"
        'version: "2019"\n'
        "sort: by_weight\n"
        "...\n"
        f"{body}\n"
    )


class ParseLegacyDictTests(unittest.TestCase):
    def test_parses_sections_and_normalizes_whitespace(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "dieziu.dict.yaml"
            p.write_text(
                _make_legacy_dict(
                    "dieziu",
                    (
                        "# 字典字音\n"
                        "潮\tdie5\n"
                        "\n"
                        "# 普通註釋\n"
                        "食飯\tziah8   bung7\n"
                        "# 增補字音\n"
                        "囥\tkng3\n"
                        "# 字典字音（續）\n"
                        "語\tghv2\n"
                    ),
                ),
                encoding="utf-8",
            )
            rows = parse_legacy_dict(p)
            self.assertEqual(
                rows,
                [
                    ("潮", "die5", "dieghv"),
                    ("食飯", "ziah8 bung7", "dieghv"),
                    ("囥", "kng3", "dieghv-ext"),
                    ("語", "ghv2", "dieghv"),
                ],
            )


class MigrateIntegrationTests(unittest.TestCase):
    def test_migrate_6_accent_parity_dedup_and_provenance(self) -> None:
        accents = canonical_accent_ids(CONFIG_DIR)
        with tempfile.TemporaryDirectory() as tmp:
            src_dir = Path(tmp) / "legacy"
            out_dir = Path(tmp) / "data"
            src_dir.mkdir()

            for acc in accents:
                lines = [
                    "# 字典字音",
                    "人\tnang5",
                    "人\tnang5",  # duplicate row within same accent file
                ]
                # Regional 2-vs-4 split
                if acc in ("dieziu", "tenghai"):
                    lines.append("潮\tdie5")
                else:
                    lines.append("潮\tdio5")
                # 5-of-6 vs 1-of-6 split
                if acc == "dioion":
                    lines.append("語\tghu2")
                else:
                    lines.append("語\tghv2")
                # Mixed provenance: 'dieghv' in dieziu, 'dieghv-ext' in others -> must resolve to 'dieghv'
                if acc == "dieziu":
                    lines.append("茶\tde5")
                    lines.append("# 增補")
                else:
                    lines.append("# 增補")
                    lines.append("茶\tde5")
                # Pure dieghv-ext char & phrase
                lines.append("囥\tkng3")
                lines.append("潮人\t" + ("die5 nang5" if acc in ("dieziu", "tenghai") else "dio5 nang5"))

                (src_dir / f"{acc}.dict.yaml").write_text(
                    _make_legacy_dict(acc, "\n".join(lines)),
                    encoding="utf-8",
                )

            n_chars, n_phrases = migrate(src_dir, out_dir)
            self.assertEqual(n_chars, 7)
            self.assertEqual(n_phrases, 2)

            chars = {(e.text, e.pengim): e for e in load_tsv(out_dir / "characters.tsv", CHAR_COLUMNS)}
            phrases = {(e.text, e.pengim): e for e in load_tsv(out_dir / "phrases.tsv", PHRASE_COLUMNS)}

            self.assertEqual(chars[("人", "nang5")].accents, "all")
            self.assertEqual(chars[("潮", "die5")].accents, "dieziu,tenghai")
            self.assertEqual(chars[("潮", "dio5")].accents, "suantau,riaupeng,gekion,dioion")
            self.assertEqual(chars[("語", "ghv2")].accents, "all,-dioion")
            self.assertEqual(chars[("語", "ghu2")].accents, "dioion")
            self.assertEqual(chars[("茶", "de5")].source, "dieghv")
            self.assertEqual(chars[("囥", "kng3")].source, "dieghv-ext")

            self.assertEqual(phrases[("潮人", "die5 nang5")].accents, "dieziu,tenghai")
            self.assertEqual(phrases[("潮人", "dio5 nang5")].accents, "suantau,riaupeng,gekion,dioion")

            # Migrated TSVs must pass strict dataset validation cleanly
            errors, warnings = validate_dataset(out_dir, CONFIG_DIR)
            self.assertEqual(errors, [])
            self.assertEqual(warnings, [])

    def test_migrate_raises_when_legacy_dict_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src_dir = Path(tmp) / "empty"
            src_dir.mkdir()
            with self.assertRaises(FileNotFoundError):
                migrate(src_dir, Path(tmp) / "out")

    def test_cli_main(self) -> None:
        accents = canonical_accent_ids(CONFIG_DIR)
        with tempfile.TemporaryDirectory() as tmp:
            src_dir = Path(tmp) / "legacy"
            out_dir = Path(tmp) / "data"
            src_dir.mkdir()
            for acc in accents:
                (src_dir / f"{acc}.dict.yaml").write_text(
                    _make_legacy_dict(acc, "人\tnang5\n"),
                    encoding="utf-8",
                )
            stdout = io.StringIO()
            with (
                mock.patch.object(
                    sys,
                    "argv",
                    ["migrate_dieghv.py", "--source-dir", str(src_dir), "--out-dir", str(out_dir)],
                ),
                contextlib.redirect_stdout(stdout),
            ):
                migrate_dieghv.main()
            self.assertIn("100% 6-accent parity", stdout.getvalue())
            self.assertTrue((out_dir / "characters.tsv").exists())
            self.assertTrue((out_dir / "phrases.tsv").exists())


if __name__ == "__main__":
    unittest.main()
