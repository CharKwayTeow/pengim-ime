"""Unit and integration tests for scripts/stats.py: metrics calculation, rendering, sync, and CLI."""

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

import stats
from common import (
    CHAR_COLUMNS,
    CONFIG_DIR,
    DATA_DIR,
    LAYER_ORDER,
    PHRASE_COLUMNS,
    REPO_ROOT,
    LexiconEntry,
    write_tsv,
)
from stats import (
    METRICS_END,
    METRICS_START,
    compute_metrics,
    render_metrics_doc,
    render_summary_en,
    render_summary_zh,
    replace_metrics_block,
    update_or_check_files,
)


class ComputeMetricsTests(unittest.TestCase):
    def test_compute_metrics_exact_counts_on_synthetic_dataset(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_data = Path(tmp)
            write_tsv(
                tmp_data / "characters.tsv",
                CHAR_COLUMNS,
                [
                    LexiconEntry("分", "bung1", "all", layer="C", source="community"),
                    LexiconEntry("分", "hung1", "all", layer="L", source="dieghv"),
                    LexiconEntry("囥", "kng3", "all", layer="C,B", source="community"),
                    LexiconEntry("語", "ghu2", "dioion", layer="", source=""),
                    LexiconEntry("語", "ghv2", "all,-dioion", layer="", source="dieghv"),
                    LexiconEntry("髧", "dam5", "dieziu", layer="C,B", source="community"),
                ],
            )
            write_tsv(
                tmp_data / "phrases.tsv",
                PHRASE_COLUMNS,
                [
                    LexiconEntry("食飯", "ziah8 bung7", "all", layer="C", weight="200", source="community"),
                    LexiconEntry("潮州", "die5 ziu1", "dieziu,tenghai", layer="C", source="community"),
                ],
            )
            m = compute_metrics(tmp_data, CONFIG_DIR)
            t = m["totals"]
            self.assertEqual(t["unique_chars"], 4)
            self.assertEqual(t["canonical_char_rows"], 6)
            self.assertEqual(t["chars_in_all_accents"], 3)  # 分, 囥, 語
            self.assertEqual(t["unique_phrases"], 2)
            self.assertEqual(t["canonical_phrase_rows"], 2)
            self.assertEqual(t["phrases_in_all_accents"], 1)  # 食飯
            self.assertEqual(t["accents"], 6)
            self.assertEqual(t["frontends"], 4)
            self.assertEqual(t["tone_modes"], 2)
            self.assertEqual(t["rime_schemas"], 48)

            by_acc = {r["id"]: r for r in m["per_accent"]}
            self.assertEqual(by_acc["dieziu"]["unique_chars"], 4)
            self.assertEqual(by_acc["dieziu"]["char_readings"], 5)
            self.assertEqual(by_acc["dieziu"]["unique_phrases"], 2)
            self.assertEqual(by_acc["dioion"]["unique_chars"], 3)
            self.assertEqual(by_acc["dioion"]["char_readings"], 4)
            self.assertEqual(by_acc["dioion"]["unique_phrases"], 1)

            self.assertEqual(
                m["by_source"]["characters"],
                {"(unspecified)": 1, "community": 3, "dieghv": 2},
            )
            self.assertEqual(m["by_layer"]["characters"]["C"], 3)
            self.assertEqual(m["by_layer"]["characters"]["B"], 2)
            self.assertEqual(m["by_layer"]["characters"]["L"], 1)
            self.assertEqual(m["by_layer"]["characters"]["(unmarked)"], 2)

    def test_real_dataset_metrics_invariants(self) -> None:
        m = compute_metrics(DATA_DIR, CONFIG_DIR)
        t = m["totals"]
        self.assertGreater(t["unique_chars"], 13000)
        self.assertGreater(t["unique_phrases"], 2500)
        self.assertEqual(t["accents"], 6)
        self.assertEqual(t["frontends"], 4)
        self.assertEqual(t["tone_modes"], 2)
        self.assertEqual(t["rime_schemas"], 48)
        self.assertEqual(
            sum(m["by_source"]["characters"].values()),
            t["canonical_char_rows"],
        )
        self.assertEqual(
            sum(m["by_source"]["phrases"].values()),
            t["canonical_phrase_rows"],
        )
        self.assertEqual(
            [r["en_name"] for r in m["per_accent"]],
            ["Teochew", "Swatow", "Tenghai", "Jaopeng", "Kityang", "Teoyeo"],
        )


class RenderAndUpdateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.metrics = compute_metrics(DATA_DIR, CONFIG_DIR)

    def test_render_zh_en_and_full_metrics_doc(self) -> None:
        zh = render_summary_zh(self.metrics)
        en = render_summary_en(self.metrics)
        doc = render_metrics_doc(self.metrics)

        for zh_name, en_name in (
            ("潮州", "Teochew"),
            ("汕頭", "Swatow"),
            ("澄海", "Tenghai"),
            ("饒平", "Jaopeng"),
            ("揭陽", "Kityang"),
            ("潮陽", "Teoyeo"),
        ):
            self.assertIn(f"{zh_name}（{en_name}）", zh)
            self.assertIn(f"{en_name} ({zh_name})", en)

        self.assertIn("總覽與各口音覆蓋", doc)
        self.assertIn("資料來源分佈", doc)
        self.assertIn("文白與用字標記分佈", doc)
        for code in LAYER_ORDER:
            self.assertIn(f"| `{code}` |", doc)

    def test_replace_metrics_block(self) -> None:
        src = f"before\n{METRICS_START}\nold\n{METRICS_END}\nafter\n"
        updated = replace_metrics_block(src, "new body")
        self.assertEqual(updated, f"before\n{METRICS_START}\nnew body\n{METRICS_END}\nafter\n")

        with self.assertRaises(ValueError):
            replace_metrics_block("no markers here", "new body")

    def test_update_and_check_cycle_in_temp_repo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text(
                f"# Title\n{METRICS_START}\nstale\n{METRICS_END}\n",
                encoding="utf-8",
            )
            (root / "README.en.md").write_text(
                f"# Title\n{METRICS_START}\nstale\n{METRICS_END}\n",
                encoding="utf-8",
            )

            # check_only detects all 4 stale/missing files without writing them
            stale = update_or_check_files(self.metrics, repo_root=root, check_only=True)
            self.assertEqual(
                set(stale),
                {"docs/METRICS.md", "docs/metrics.json", "README.md", "README.en.md"},
            )
            self.assertFalse((root / "docs" / "METRICS.md").exists())

            # update writes all 4 files cleanly
            updated = update_or_check_files(self.metrics, repo_root=root, check_only=False)
            self.assertEqual(len(updated), 4)
            self.assertEqual(
                json.loads((root / "docs" / "metrics.json").read_text(encoding="utf-8")),
                self.metrics,
            )

            # subsequent check_only reports zero stale files
            self.assertEqual(
                update_or_check_files(self.metrics, repo_root=root, check_only=True),
                [],
            )

    def test_committed_repo_metrics_files_are_up_to_date(self) -> None:
        stale = update_or_check_files(self.metrics, repo_root=REPO_ROOT, check_only=True)
        self.assertEqual(stale, [], f"Run 'python3 scripts/stats.py --update'; stale: {stale}")

    def test_cli_formats_and_check(self) -> None:
        for fmt, expected in (
            ("zh", "潮州（Teochew）"),
            ("en", "Teochew (潮州)"),
            ("release", "詞庫收錄統計"),
        ):
            with self.subTest(fmt=fmt):
                stdout = io.StringIO()
                with (
                    mock.patch.object(sys, "argv", ["stats.py", "--format", fmt]),
                    contextlib.redirect_stdout(stdout),
                ):
                    rc = stats.main()
                self.assertEqual(rc, 0)
                self.assertIn(expected, stdout.getvalue())

        # JSON output parses cleanly
        stdout = io.StringIO()
        with (
            mock.patch.object(sys, "argv", ["stats.py", "--format", "json"]),
            contextlib.redirect_stdout(stdout),
        ):
            rc = stats.main()
        self.assertEqual(rc, 0)
        parsed = json.loads(stdout.getvalue())
        self.assertEqual(parsed["totals"]["accents"], 6)

        # --check returns 0 on committed up-to-date repo
        stdout = io.StringIO()
        with (
            mock.patch.object(sys, "argv", ["stats.py", "--check"]),
            contextlib.redirect_stdout(stdout),
        ):
            rc = stats.main()
        self.assertEqual(rc, 0)
        self.assertIn("up to date", stdout.getvalue())

        # --check returns 1 on stale temp repo; --update writes files, then reports already up to date
        orig_update = stats.update_or_check_files
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            scoped = lambda m, check_only=False: orig_update(m, repo_root=tmp_root, check_only=check_only)
            with mock.patch.object(stats, "update_or_check_files", side_effect=scoped):
                stderr = io.StringIO()
                with (
                    mock.patch.object(sys, "argv", ["stats.py", "--check"]),
                    contextlib.redirect_stderr(stderr),
                ):
                    rc = stats.main()
                self.assertEqual(rc, 1)
                self.assertIn("out of date", stderr.getvalue())

                stdout = io.StringIO()
                with (
                    mock.patch.object(sys, "argv", ["stats.py", "--update"]),
                    contextlib.redirect_stdout(stdout),
                ):
                    rc = stats.main()
                self.assertEqual(rc, 0)
                self.assertIn("Updated metrics in:", stdout.getvalue())

                stdout = io.StringIO()
                with (
                    mock.patch.object(sys, "argv", ["stats.py", "--update"]),
                    contextlib.redirect_stdout(stdout),
                ):
                    rc = stats.main()
                self.assertEqual(rc, 0)
                self.assertIn("already up to date", stdout.getvalue())


if __name__ == "__main__":
    unittest.main()
