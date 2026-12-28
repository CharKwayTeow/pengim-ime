"""Unit tests for scripts/common.py: config loading, accent expressions, phonology, layers, and TSV I/O."""

from __future__ import annotations

import itertools
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from common import (
    CHAR_COLUMNS,
    CONFIG_DIR,
    LAYER_LABELS,
    LAYER_ORDER,
    PHRASE_COLUMNS,
    LexiconEntry,
    canonical_accent_ids,
    compact_accents,
    expand_accents,
    load_accents,
    load_frontends,
    load_tsv,
    parse_layers,
    validate_pengim,
    validate_syllable,
    write_tsv,
)


class ConfigLoadingTests(unittest.TestCase):
    def test_load_accents_uses_traditional_teochew_names(self) -> None:
        accents = load_accents(CONFIG_DIR)
        self.assertEqual(len(accents), 6)
        self.assertEqual(
            [(a["id"], a["zh_name"], a["en_name"]) for a in accents],
            [
                ("dieziu", "潮州", "Teochew"),
                ("suantau", "汕頭", "Swatow"),
                ("tenghai", "澄海", "Tenghai"),
                ("riaupeng", "饒平", "Jaopeng"),
                ("gekion", "揭陽", "Kityang"),
                ("dioion", "潮陽", "Teoyeo"),
            ],
        )
        for accent in accents:
            self.assertIsInstance(accent["coda_mergers"], list)

    def test_load_frontends_structure(self) -> None:
        frontends = load_frontends(CONFIG_DIR)
        self.assertEqual([f["id"] for f in frontends], ["pengim", "gd60", "mtr", "ggn"])
        self.assertEqual([f["suffix"] for f in frontends], ["", "_60", "_mtr", "_ggn"])
        required_keys = {
            "id",
            "suffix",
            "zh_name",
            "en_name",
            "description",
            "coda_style",
            "transform_algebra",
            "extra_algebra",
            "preedit_format",
            "comment_format",
        }
        for fe in frontends:
            self.assertTrue(required_keys.issubset(fe.keys()))

    def test_canonical_accent_ids(self) -> None:
        self.assertEqual(
            canonical_accent_ids(CONFIG_DIR),
            ("dieziu", "suantau", "tenghai", "riaupeng", "gekion", "dioion"),
        )


class AccentExpressionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.accents = canonical_accent_ids(CONFIG_DIR)

    def test_expand_all_single_multi_and_exclusions(self) -> None:
        self.assertEqual(expand_accents("all", self.accents), list(self.accents))
        self.assertEqual(expand_accents("dieziu", self.accents), ["dieziu"])
        self.assertEqual(
            expand_accents("tenghai,dieziu", self.accents),
            ["dieziu", "tenghai"],
        )
        self.assertEqual(
            expand_accents("all,-dioion", self.accents),
            ["dieziu", "suantau", "tenghai", "riaupeng", "gekion"],
        )
        self.assertEqual(
            expand_accents("all,-dioion,-dieziu", self.accents),
            ["suantau", "tenghai", "riaupeng", "gekion"],
        )

    def test_expand_rejects_invalid_expressions(self) -> None:
        invalid_cases = (
            "",
            "   ",
            "unknown",
            "all,dieziu",
            "dieziu,all",
            "-dioion",
            "dieziu,-dioion",
            "dieziu,dieziu",
            "all,-dioion,-dioion",
            "all,-unknown",
            "dieziu, tenghai",
            "dieziu,",
            ",dieziu",
            "all,-dieziu,-suantau,-tenghai,-riaupeng,-gekion,-dioion",
        )
        for bad in invalid_cases:
            with self.subTest(expr=bad):
                with self.assertRaises(ValueError):
                    expand_accents(bad, self.accents)

    def test_compact_canonical_forms(self) -> None:
        self.assertEqual(compact_accents(self.accents, self.accents), "all")
        for excluded in self.accents:
            subset = [a for a in self.accents if a != excluded]
            self.assertEqual(compact_accents(subset, self.accents), f"all,-{excluded}")
        self.assertEqual(
            compact_accents(["tenghai", "dieziu", "dieziu"], self.accents),
            "dieziu,tenghai",
        )
        self.assertEqual(compact_accents(["gekion"], self.accents), "gekion")
        # When fewer than 4 total accents exist, do not use 'all,-x' shorthand
        self.assertEqual(compact_accents(["a", "b"], ["a", "b", "c"]), "a,b")

    def test_compact_rejects_empty_or_unknown(self) -> None:
        with self.assertRaises(ValueError):
            compact_accents([], self.accents)
        with self.assertRaises(ValueError):
            compact_accents(["dieziu", "bogus"], self.accents)

    def test_exhaustive_63_subset_roundtrip(self) -> None:
        """Every non-empty subset of the 6 accents round-trips compact -> expand cleanly."""
        count = 0
        for r in range(1, len(self.accents) + 1):
            for combo in itertools.combinations(self.accents, r):
                expr = compact_accents(combo, self.accents)
                expanded = expand_accents(expr, self.accents)
                self.assertEqual(expanded, list(combo))
                count += 1
        self.assertEqual(count, 63)


class PengimPhonologyTests(unittest.TestCase):
    def test_valid_regular_and_syllabic_nasal_syllables(self) -> None:
        valid = (
            # Zero-initial vowels & rhymes
            "a1",
            "e5",
            "i1",
            "o2",
            "u6",
            "v7",
            "ai3",
            "iau1",
            "uan1",
            "eng1",
            "ah4",
            "ok8",
            "ap4",
            "ik8",
            # Digraph and single-letter initials
            "bhou5",
            "bhak8",
            "ghv2",
            "ghu2",
            "nga1",
            "ngou5",
            "die5",
            "ziah8",
            "bak4",
            "bung7",
            "suan1",
            "toin2",
            "dan3",
            "sian1",
            "dah4",
            "riong5",
            "sanh4",
            # Standalone and consonant-initial syllabic nasals
            "m6",
            "m5",
            "mh4",
            "mh8",
            "ng5",
            "ng7",
            "ngh4",
            "ngh8",
            "mng5",
            "hng5",
            "hngh4",
            "sng3",
            "dng5",
            "kng3",
            "tng1",
            "bhng5",
            "ghng5",
        )
        for syl in valid:
            with self.subTest(syl=syl):
                self.assertIsNone(validate_syllable(syl))

    def test_checked_coda_and_tone_invariant(self) -> None:
        # Checked codas (-p, -k, -h) cannot take non-checked tones (1,2,3,5,6,7)
        for coda in ("p", "k", "h"):
            for tone in ("1", "2", "3", "5", "6", "7"):
                syl = f"ba{coda}{tone}"
                with self.subTest(syl=syl):
                    err = validate_syllable(syl)
                    self.assertIsNotNone(err)
                    self.assertIn("checked coda", err)

        # Open/nasal codas cannot take checked tones (4, 8)
        for body in ("ba", "ban", "bam", "bang", "m", "ng", "hng"):
            for tone in ("4", "8"):
                syl = f"{body}{tone}"
                with self.subTest(syl=syl):
                    err = validate_syllable(syl)
                    self.assertIsNotNone(err)
                    self.assertIn("checked tone", err)

    def test_invalid_syllable_syntax(self) -> None:
        invalid = (
            "",
            "die",       # missing tone
            "die0",      # tone 0
            "die9",      # tone 9
            "DIE5",      # uppercase
            "fong1",     # 'f' is not a canonical initial
            "jia1",      # 'j' is not canonical
            "qing1",     # 'q' is not canonical
            "wang5",     # 'w' is not canonical
            "xi1",       # 'x' is not canonical
            "yang5",     # 'y' is not canonical
            "hm5",       # consonant + syllabic 'm' not valid
            "aeio1",     # >3 vowels
            "die5a",     # trailing letters
            "d1e5",      # digit inside syllable
        )
        for syl in invalid:
            with self.subTest(syl=syl):
                self.assertIsNotNone(validate_syllable(syl))

    def test_validate_pengim_single_and_multi_syllable(self) -> None:
        self.assertEqual(validate_pengim("die5"), [])
        self.assertEqual(validate_pengim("ziah8 bung7"), [])
        self.assertEqual(validate_pengim("ga1 gi7 nang5"), [])

        self.assertTrue(validate_pengim(""))
        self.assertTrue(validate_pengim(" die5"))
        self.assertTrue(validate_pengim("die5 "))
        self.assertTrue(validate_pengim("ziah8  bung7"))
        self.assertTrue(validate_pengim("ziah8\tbung7"))
        errs = validate_pengim("ziah7 bung4")
        self.assertEqual(len(errs), 2)


class LayerCodeTests(unittest.TestCase):
    def test_parse_valid_layers(self) -> None:
        self.assertEqual(parse_layers(""), [])
        self.assertEqual(LAYER_ORDER, ("L", "C", "B", "S", "J", "H", "F", "T"))
        for code in LAYER_ORDER:
            self.assertIn(code, LAYER_LABELS)
            self.assertEqual(parse_layers(code), [code])
        self.assertEqual(parse_layers("C,B"), ["C", "B"])
        self.assertEqual(parse_layers("C,J"), ["C", "J"])
        self.assertEqual(parse_layers("L,C,B,S,J,H,F,T"), list(LAYER_ORDER))

    def test_parse_invalid_layers(self) -> None:
        for bad in ("Z", "c", "C,C", "C, B", " C", "C,", ",C", "C,X"):
            with self.subTest(layer=bad):
                with self.assertRaises(ValueError):
                    parse_layers(bad)


class TsvIoTests(unittest.TestCase):
    def test_write_and_load_tsv_roundtrip(self) -> None:
        entries = [
            LexiconEntry("囥", "kng3", "all", "C,B", "", "community", "藏、收起"),
            LexiconEntry("𨑨", "tik4", "all,-gekion", "C,B", "", "community", "Ext B char"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sub" / "characters.tsv"
            write_tsv(path, CHAR_COLUMNS, entries)

            raw = path.read_bytes()
            self.assertNotIn(b"\r\n", raw)
            self.assertTrue(raw.endswith(b"\n"))

            loaded = load_tsv(path, CHAR_COLUMNS)
            self.assertEqual(len(loaded), 2)
            self.assertEqual(loaded[0], LexiconEntry("囥", "kng3", "all", "C,B", "", "community", "藏、收起", lineno=2))
            self.assertEqual(loaded[1].text, "𨑨")
            self.assertEqual(loaded[1].lineno, 3)

    def test_load_tsv_skips_blank_lines_and_tracks_lineno(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "phrases.tsv"
            path.write_text(
                "\t".join(PHRASE_COLUMNS)
                + "\n"
                + "食飯\tziah8 bung7\tall\tC\t200\tcommunity\t\n"
                + "\n"
                + "食茶\tziah8 de5\tall\tC\t200\tcommunity\t\n",
                encoding="utf-8",
            )
            loaded = load_tsv(path, PHRASE_COLUMNS)
            self.assertEqual([e.lineno for e in loaded], [2, 4])

    def test_load_tsv_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            empty = Path(tmp) / "empty.tsv"
            empty.write_text("", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_tsv(empty, CHAR_COLUMNS)

            bad_header = Path(tmp) / "bad_header.tsv"
            bad_header.write_text("wrong\theader\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_tsv(bad_header, CHAR_COLUMNS)

            bad_cols = Path(tmp) / "bad_cols.tsv"
            bad_cols.write_text("\t".join(CHAR_COLUMNS) + "\n潮\tdie5\tall\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_tsv(bad_cols, CHAR_COLUMNS)

    def test_write_tsv_rejects_control_characters(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "out.tsv"
            for bad_note in ("has\ttab", "has\nnewline", "has\rcr"):
                with self.subTest(note=bad_note):
                    with self.assertRaises(ValueError):
                        write_tsv(
                            path,
                            CHAR_COLUMNS,
                            [LexiconEntry("潮", "die5", "all", note=bad_note)],
                        )


if __name__ == "__main__":
    unittest.main()
