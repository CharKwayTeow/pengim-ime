"""Unit and integration tests for pengim-ime data validation and build pipeline."""

from __future__ import annotations

import re
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from build import build_all, format_dict_code
from common import (
    CHAR_COLUMNS,
    CONFIG_DIR,
    DATA_DIR,
    PHRASE_COLUMNS,
    LexiconEntry,
    canonical_accent_ids,
    compact_accents,
    expand_accents,
    parse_layers,
    validate_pengim,
    validate_syllable,
    write_tsv,
)
from validate import validate_dataset


class AccentExpressionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.accents = canonical_accent_ids(CONFIG_DIR)

    def test_expand_all_and_exclusions(self) -> None:
        self.assertEqual(expand_accents("all", self.accents), list(self.accents))
        self.assertEqual(
            expand_accents("all,-dioion", self.accents),
            ["dieziu", "suantau", "tenghai", "riaupeng", "gekion"],
        )
        self.assertEqual(
            expand_accents("tenghai,dieziu", self.accents),
            ["dieziu", "tenghai"],
        )

    def test_expand_invalid(self) -> None:
        for bad in ("", "unknown", "all,dieziu", "-dioion", "dieziu,dieziu", "all,-dioion,-dioion", "all,-x", "dieziu, tenghai"):
            with self.assertRaises(ValueError, msg=f"should reject {bad!r}"):
                expand_accents(bad, self.accents)

    def test_compact_roundtrip(self) -> None:
        self.assertEqual(compact_accents(self.accents, self.accents), "all")
        self.assertEqual(
            compact_accents(["dieziu", "suantau", "tenghai", "riaupeng", "gekion"], self.accents),
            "all,-dioion",
        )
        self.assertEqual(
            compact_accents(["tenghai", "dieziu"], self.accents),
            "dieziu,tenghai",
        )


class PhonologyAndLayerTests(unittest.TestCase):
    def test_valid_syllables(self) -> None:
        for syl in (
            "a1",
            "die5",
            "ghv2",
            "ziah8",
            "bak4",
            "ng5",
            "ngh4",
            "mng5",
            "hng5",
            "hngh4",
            "sng3",
            "dng5",
            "m6",
            "mh4",
            "bung7",
            "suan1",
        ):
            self.assertIsNone(validate_syllable(syl), f"unexpected error for {syl}")

    def test_invalid_syllables(self) -> None:
        for syl in ("die9", "die0", "die4", "ziah7", "bak1", "DIE5", "fong1", ""):
            self.assertIsNotNone(validate_syllable(syl), f"should reject {syl!r}")

    def test_layer_codes(self) -> None:
        self.assertEqual(parse_layers(""), [])
        self.assertEqual(parse_layers("L"), ["L"])
        self.assertEqual(parse_layers("C,J"), ["C", "J"])
        self.assertEqual(
            format_dict_code(LexiconEntry("食飯", "ziah8 bung7", "all", layer="C,B")),
            "ziah8 bung7(CB)",
        )
        with self.assertRaises(ValueError):
            parse_layers("Z")
        with self.assertRaises(ValueError):
            parse_layers("C,C")


class ValidationAndBuildIntegrationTests(unittest.TestCase):
    def test_real_dataset_validates_cleanly(self) -> None:
        errors, _warnings = validate_dataset(DATA_DIR, CONFIG_DIR)
        self.assertEqual(errors, [])

    def test_validator_catches_bad_entries(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_data = Path(tmp)
            write_tsv(
                tmp_data / "characters.tsv",
                CHAR_COLUMNS,
                [
                    LexiconEntry("潮", "die5", "all"),
                    LexiconEntry("潮", "die5", "dieziu"),  # duplicate accent overlap
                    LexiconEntry("食", "ziah7", "all"),    # checked coda with tone 7
                ],
            )
            write_tsv(
                tmp_data / "phrases.tsv",
                PHRASE_COLUMNS,
                [
                    LexiconEntry("食飯", "ziah8", "all"),  # 2 chars, 1 syllable, no 'F' layer
                ],
            )
            errors, _ = validate_dataset(tmp_data, CONFIG_DIR)
            self.assertGreaterEqual(len(errors), 3)

    def test_contraction_layer_F_allowed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_data = Path(tmp)
            write_tsv(
                tmp_data / "characters.tsv",
                CHAR_COLUMNS,
                [
                    LexiconEntry("勿", "mai3", "all", layer="C"),
                    LexiconEntry("愛", "ain3", "all", layer="C"),
                ],
            )
            write_tsv(
                tmp_data / "phrases.tsv",
                PHRASE_COLUMNS,
                [
                    LexiconEntry("勿愛", "mai3", "all", layer="C,F", source="community"),
                ],
            )
            errors, _ = validate_dataset(tmp_data, CONFIG_DIR)
            self.assertEqual(errors, [])

    def test_build_and_release_zips(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "rime"
            rel_dir = Path(tmp) / "releases"
            stats = build_all(
                data_dir=DATA_DIR,
                config_dir=CONFIG_DIR,
                out_dir=out_dir,
                release_dir=rel_dir,
                version="v0.1.0-test",
            )
            self.assertEqual(stats["dicts"], 6)
            self.assertEqual(stats["schemas"], 24)
            self.assertEqual(stats["zips"], 7)

            # Verify Issue #13 fix in generated *_60.schema.yaml comment_format:
            # Must use explicit ASCII consonant class, never negated UTF-8 [^aeêiou]
            gd60_text = (out_dir / "dieziu_60.schema.yaml").read_text(encoding="utf-8")
            self.assertNotIn("[^aeêiou]", gd60_text)
            self.assertIn("xform/(\\<|[bcdfghklmnprstz])ng(h?)(\\d)/$1en$2$3/", gd60_text)
            self.assertIn("xform/\\([A-Z]+\\)//", gd60_text)
            self.assertIn("xlit/LCBSJHFT/文白本俗借訓合臺/", gd60_text)

            # Verify release zip structure is flat (ready for Hamster / Weasel / Squirrel / Fcitx5)
            dz_zip = rel_dir / "pengim-ime-v0.1.0-test-dieziu.zip"
            self.assertTrue(dz_zip.exists())
            with zipfile.ZipFile(dz_zip) as zf:
                names = set(zf.namelist())
                self.assertIn("dieziu.dict.yaml", names)
                self.assertIn("dieziu.schema.yaml", names)
                self.assertIn("dieziu_60.schema.yaml", names)
                self.assertIn("dieziu_mtr.schema.yaml", names)
                self.assertIn("dieziu_ggn.schema.yaml", names)
                self.assertIn("default.custom.yaml", names)
                self.assertIn("INSTALL.txt", names)
                self.assertIn("LICENSE", names)
                self.assertTrue(all("/" not in n for n in names), "ZIP should have flat layout")

            # Verify SHA256SUMS.txt covers all 7 zips
            sums = (rel_dir / "SHA256SUMS.txt").read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(sums), 7)
            for line in sums:
                self.assertRegex(line, r"^[0-9a-f]{64}  pengim-ime-v0\.1\.0-test-[a-z]+\.zip$")

    def test_gd60_comment_regex_does_not_corrupt_eng(self) -> None:
        """Regression test for dieghv Issue #13 (êng must stay êng, not êen)."""
        # Simulate gd60 comment_format pipeline in Python
        def sim_gd60_comment(code: str) -> str:
            s = re.sub(r"p(\d)", r"b\1", code)
            s = re.sub(r"k(\d)", r"g\1", s)
            s = s.replace("au", "ao")
            s = s.replace("e", "ê")
            s = s.replace("v", "e")
            s = re.sub(r"(\b|[bcdfghklmnprstz])ng(h?)(\d)", r"\1en\2\3", s)
            return s

        self.assertEqual(sim_gd60_comment("eng1"), "êng1")
        self.assertEqual(sim_gd60_comment("dvng5"), "deng5")
        self.assertEqual(sim_gd60_comment("hng5"), "hen5")
        self.assertEqual(sim_gd60_comment("ng5"), "en5")
        self.assertEqual(sim_gd60_comment("ngh4"), "enh4")
        self.assertEqual(sim_gd60_comment("tiep4(L)"), "tiêb4(L)")

    def test_ggn_comment_regex_preserves_syllabic_en(self) -> None:
        """Ensure nasalization superscript runs before syllabic ng->en in ggn."""
        def sim_ggn_comment(code: str) -> str:
            s = re.sub(r"\bc", "ch", code)
            s = re.sub(r"\bz", "j", s)
            s = re.sub(r"\br", "y", s)
            s = s.replace("au", "ao")
            s = s.replace("v", "eu")
            s = re.sub(r"n(\d)", r"ⁿ\1", s)
            s = re.sub(r"(\b|[bcdfghjklmnpqrstwyz])ng(h?)(\d)", r"\1en\2\3", s)
            return s

        self.assertEqual(sim_ggn_comment("hng5"), "hen5")
        self.assertEqual(sim_ggn_comment("dan3"), "daⁿ3")
        self.assertEqual(sim_ggn_comment("ziah8"), "jiah8")
        self.assertEqual(sim_ggn_comment("ghv2"), "gheu2")


class MetricsTests(unittest.TestCase):
    def test_compute_and_render_metrics(self) -> None:
        from stats import compute_metrics, render_metrics_doc, render_summary_en, render_summary_zh

        m = compute_metrics(DATA_DIR, CONFIG_DIR)
        self.assertGreater(m["totals"]["unique_chars"], 7400)
        self.assertGreater(m["totals"]["unique_phrases"], 150)
        self.assertEqual(len(m["per_accent"]), 6)
        for row in m["per_accent"]:
            self.assertGreater(row["unique_chars"], 7400)
            self.assertGreater(row["unique_phrases"], 100)

        self.assertIn("潮州", render_summary_zh(m))
        self.assertIn("Chaozhou", render_summary_en(m))
        self.assertIn("by_source", str(m))
        self.assertIn("資料來源分佈", render_metrics_doc(m))


if __name__ == "__main__":
    unittest.main()
