"""Unit and integration tests for scripts/lookup.py: search, preview, compare, diff, and CLI."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import lookup
from common import CHAR_COLUMNS, CONFIG_DIR, DATA_DIR, PHRASE_COLUMNS, LexiconEntry, write_tsv
from lookup import (
    apply_rime_rules,
    compare_accents,
    diff_datasets,
    load_git_snapshot,
    preview_reading,
    search_entries,
)


class PreviewAndRuleTests(unittest.TestCase):
    def test_apply_rime_rules(self) -> None:
        rules = ["xform/p(\\d)/b$1/", "xlit/12345678/¹²³⁴⁵⁶⁷⁸/"]
        self.assertEqual(apply_rime_rules("tiep4", rules), "tieb⁴")

    def test_preview_reading_all_4_frontends(self) -> None:
        rows = preview_reading("ziah8 bung7", layer="C,B", config_dir=CONFIG_DIR)
        by_id = {r["id"]: r for r in rows}
        self.assertEqual(set(by_id), {"pengim", "gd60", "mtr", "ggn"})
        self.assertEqual(by_id["pengim"]["comment"], "ziah⁸ bung⁷【白本】")
        self.assertEqual(by_id["pengim"]["toneless_key"], "ziah bung")
        self.assertEqual(by_id["pengim"]["tone_key"], "ziah8 bung7")
        self.assertEqual(by_id["mtr"]["toneless_key"], "tsiah pung")
        self.assertEqual(by_id["mtr"]["tone_key"], "tsiah8 pung7")
        self.assertEqual(by_id["ggn"]["toneless_key"], "jiah bung")
        self.assertEqual(by_id["ggn"]["tone_key"], "jiah8 bung7")

        # Verify gd60 Issue #13 & tone keys via preview_reading
        gd60_eng = {r["id"]: r for r in preview_reading("eng1 tiep4", config_dir=CONFIG_DIR)}["gd60"]
        self.assertEqual(gd60_eng["comment"], "êng¹ tiêb⁴")
        self.assertEqual(gd60_eng["toneless_key"], "eeng tieeb")
        self.assertEqual(gd60_eng["tone_key"], "eeng1 tieeb4")

        with self.assertRaises(ValueError):
            preview_reading("ziah7", config_dir=CONFIG_DIR)


class SearchCompareDiffTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.data_dir = Path(self._tmp.name)
        write_tsv(
            self.data_dir / "characters.tsv",
            CHAR_COLUMNS,
            [
                LexiconEntry("潮", "die5", "dieziu,tenghai", source="dieghv"),
                LexiconEntry("潮", "dio5", "suantau,riaupeng,gekion,dioion", source="dieghv"),
                LexiconEntry("語", "ghu2", "dioion", source="dieghv"),
                LexiconEntry("語", "ghv2", "all,-dioion", source="dieghv"),
                LexiconEntry("骹", "ka1", "all", layer="B", source="lpc", note="leg"),
                LexiconEntry("食", "ziah8", "all", layer="C", source="dieghv"),
                LexiconEntry("飯", "bung7", "all", layer="C", source="dieghv"),
            ],
        )
        write_tsv(
            self.data_dir / "phrases.tsv",
            PHRASE_COLUMNS,
            [
                LexiconEntry("食飯", "ziah8 bung7", "all", layer="C", weight="200", source="community"),
                LexiconEntry("潮州", "die5 ziu1", "dieziu,tenghai", layer="C", weight="200", source="community"),
            ],
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_search_by_cjk_pengim_and_filters(self) -> None:
        # CJK substring vs exact
        res = search_entries("潮", data_dir=self.data_dir, config_dir=CONFIG_DIR)
        self.assertEqual(len(res), 3)  # 2 char rows + 1 phrase row
        self.assertEqual(res[0]["text"], "潮")
        res_exact = search_entries("潮", data_dir=self.data_dir, config_dir=CONFIG_DIR, exact=True)
        self.assertEqual(len(res_exact), 2)

        # Peng'im search with and without tone digits
        res_tone = search_entries("ziah8", data_dir=self.data_dir, config_dir=CONFIG_DIR)
        self.assertEqual({r["text"] for r in res_tone}, {"食", "食飯"})
        res_notone = search_entries("ziah bung", data_dir=self.data_dir, config_dir=CONFIG_DIR)
        self.assertEqual([r["text"] for r in res_notone], ["食飯"])
        res_multi_tone = search_entries("ziah8 bung7", data_dir=self.data_dir, config_dir=CONFIG_DIR)
        self.assertEqual([r["text"] for r in res_multi_tone], ["食飯"])

        # Accent, type, source, layer filters
        res_filtered = search_entries(
            "潮",
            data_dir=self.data_dir,
            config_dir=CONFIG_DIR,
            accent="suantau",
            entry_type="char",
            source="dieghv",
        )
        self.assertEqual([(r["text"], r["pengim"]) for r in res_filtered], [("潮", "dio5")])
        res_layer = search_entries("ka", data_dir=self.data_dir, config_dir=CONFIG_DIR, layer="B")
        self.assertEqual([r["text"] for r in res_layer], ["骹"])

        # Invalid accent/layer/empty query
        self.assertEqual(search_entries("   ", data_dir=self.data_dir, config_dir=CONFIG_DIR), [])
        with self.assertRaises(ValueError):
            search_entries("潮", data_dir=self.data_dir, config_dir=CONFIG_DIR, accent="unknown")
        with self.assertRaises(ValueError):
            search_entries("潮", data_dir=self.data_dir, config_dir=CONFIG_DIR, layer="Z")

    def test_compare_accents(self) -> None:
        report = compare_accents("dieziu", "dioion", data_dir=self.data_dir, config_dir=CONFIG_DIR)
        self.assertEqual(report["count_a"], 7)
        self.assertEqual(report["count_b"], 6)
        self.assertEqual(report["shared_identical"], 4)  # 骹, 食, 飯, 食飯
        self.assertEqual(report["shared_differing"], 2)  # 潮, 語
        self.assertEqual(report["only_a"], ["潮州"])
        self.assertEqual(report["only_b"], [])

        with self.assertRaises(ValueError):
            compare_accents("dieziu", "invalid", data_dir=self.data_dir, config_dir=CONFIG_DIR)

    def test_diff_datasets_and_git_snapshot(self) -> None:
        base_chars = [
            LexiconEntry("潮", "die5", "dieziu", source="dieghv"),
            LexiconEntry("舊", "gu7", "all", source="dieghv"),
        ]
        head_chars = [
            LexiconEntry("潮", "die5", "dieziu,tenghai", source="dieghv"),
            LexiconEntry("新", "sing1", "all", source="community"),
        ]
        diff = diff_datasets(base_chars, [], head_chars, [])
        c = diff["characters"]
        self.assertEqual(c["added_rows"], 1)
        self.assertEqual(c["removed_rows"], 1)
        self.assertEqual(c["changed_rows"], 1)
        self.assertEqual(c["changed_sample"][0]["changes"]["accents"], {"old": "dieziu", "new": "dieziu,tenghai"})

        # Real git HEAD snapshot parses cleanly
        git_chars, git_phrases = load_git_snapshot("HEAD")
        self.assertGreater(len(git_chars), 7000)
        self.assertGreater(len(git_phrases), 100)

        with self.assertRaises(RuntimeError):
            load_git_snapshot("nonexistent-ref-xyz-123")


class LookupCliTests(unittest.TestCase):
    def test_cli_subcommands_text_and_json_and_errors(self) -> None:
        # 1. search (text with --preview, empty result, and --json)
        for argv, needle in (
            (["lookup.py", "search", "骹", "--preview", "--limit", "3"], "4-Frontend Preview:"),
            (["lookup.py", "search", "不存在字詞XYZ"], "No matching entries"),
            (["lookup.py", "preview", "ziah8 bung7", "--layer", "C,B", "--all-accents"], "6-Accent Phonological Adaptation"),
            (["lookup.py", "compare", "dieziu", "dioion", "--limit", "5"], "Comparing dieziu vs dioion"),
            (["lookup.py", "diff", "--git", "HEAD", "--limit", "3"], "[characters]"),
        ):
            with self.subTest(argv=argv):
                stdout = io.StringIO()
                with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(stdout):
                    rc = lookup.main()
                self.assertEqual(rc, 0)
                self.assertIn(needle, stdout.getvalue())

        # JSON modes for all 4 subcommands
        with tempfile.TemporaryDirectory() as tmp:
            base_dir = Path(tmp)
            write_tsv(base_dir / "characters.tsv", CHAR_COLUMNS, [LexiconEntry("潮", "die5", "dieziu")])
            write_tsv(base_dir / "phrases.tsv", PHRASE_COLUMNS, [])

            for argv in (
                ["lookup.py", "search", "骹", "--json", "--limit", "2"],
                ["lookup.py", "preview", "die5", "--all-accents", "--json"],
                ["lookup.py", "compare", "dieziu", "suantau", "--type", "char", "--json"],
                ["lookup.py", "diff", "--base-dir", str(base_dir), "--json"],
            ):
                with self.subTest(json_argv=argv):
                    stdout = io.StringIO()
                    with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(stdout):
                        rc = lookup.main()
                    self.assertEqual(rc, 0)
                    parsed = json.loads(stdout.getvalue())
                    self.assertTrue(parsed)

        # Error exit code 1 on invalid input
        stderr = io.StringIO()
        with (
            mock.patch.object(sys, "argv", ["lookup.py", "preview", "invalid9"]),
            contextlib.redirect_stderr(stderr),
        ):
            rc = lookup.main()
        self.assertEqual(rc, 1)
        self.assertIn("ERROR:", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
