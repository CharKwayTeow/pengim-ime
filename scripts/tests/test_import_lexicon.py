"""Unit and integration tests for scripts/import_lexicon.py."""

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

import import_lexicon
from common import CHAR_COLUMNS, CONFIG_DIR, PHRASE_COLUMNS, LexiconEntry, load_tsv, write_tsv
from import_lexicon import (
    adapt_pengim_for_accent,
    adapt_syllable_for_accent,
    is_cjk_char,
    is_traditional_cjk_text,
    load_pure_simplified_chars,
    merge_sources,
    parse_hokkien_clippings,
    parse_lpc_dict,
    parse_openteochew_dicts,
    puj_to_dieghv,
    puj_to_dieghv_syllable,
)
from validate import validate_dataset


class CharacterFilterTests(unittest.TestCase):
    def test_is_cjk_char(self) -> None:
        for ch in ("潮", "㐁", "𨑨", "𠀾", "骹"):
            self.assertTrue(is_cjk_char(ch), f"expected CJK: {ch}")
        for bad in ("", "A", "1", "□", "⿰", "〡", "潮州"):
            self.assertFalse(is_cjk_char(bad), f"expected non-CJK: {bad!r}")

    def test_load_pure_simplified_chars_respects_whitelist_and_ts_keys(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            st = root / "STCharacters.txt"
            ts = root / "TSCharacters.txt"
            st.write_text(
                "与\t與\n"
                "会\t會\n"
                "床\t牀\n"   # in TRADITIONAL_WHITELIST -> kept
                "后\t後 后\n"  # maps to itself -> kept
                "眾\t眾\n"   # in TSCharacters -> kept
                "badline\n",
                encoding="utf-8",
            )
            ts.write_text("眾\t众\n", encoding="utf-8")

            pure = load_pure_simplified_chars(st, ts)
            self.assertIn("与", pure)
            self.assertIn("会", pure)
            self.assertNotIn("床", pure)
            self.assertNotIn("后", pure)
            self.assertNotIn("眾", pure)

            self.assertTrue(is_traditional_cjk_text("床鋪", pure))
            self.assertFalse(is_traditional_cjk_text("与會", pure))
            self.assertFalse(is_traditional_cjk_text("", pure))
            self.assertEqual(load_pure_simplified_chars(None, None), frozenset())


class PujConversionAndAccentAdaptationTests(unittest.TestCase):
    def test_puj_to_dieghv_syllable_and_phrase(self) -> None:
        cases = (
            ("chiah8", "ziah8"),
            ("chhio3", "cio3"),
            ("tsiah8", "ziah8"),
            ("tshiu2", "ciu2"),
            ("pheng5", "peng5"),
            ("thau5", "tau5"),
            ("khng3", "kng3"),
            ("pou1", "bou1"),
            ("tiann7", "dian7"),
            ("ka1", "ga1"),
            ("bue2", "bhue2"),
            ("gur2", "ghv2"),
            ("jit8", "rik8"),
            ("ngou2", "ngou2"),
            ("sin1", "sing1"),
            ("sit4", "sik4"),
            ("chuan1", "zuang1"),
            ("sahnn4", "sanh4"),
            ("sannh4", "sanh4"),
            ("m7", "m7"),
            ("hng1", "hng1"),
        )
        for puj, expected in cases:
            with self.subTest(puj=puj):
                self.assertEqual(puj_to_dieghv_syllable(puj), expected)

        self.assertIsNone(puj_to_dieghv_syllable(""))
        self.assertIsNone(puj_to_dieghv_syllable("chi3++++"))
        self.assertIsNone(puj_to_dieghv_syllable("nihnn1"))  # checked coda with tone 1

        self.assertEqual(puj_to_dieghv("i1--nang5"), "i1 nang5")
        self.assertEqual(puj_to_dieghv("tiann7  tieh8"), "dian7 dieh8")
        self.assertIsNone(puj_to_dieghv(""))
        self.assertIsNone(puj_to_dieghv("ka1 bad9"))

    def test_adapt_syllable_and_pengim_across_6_accents(self) -> None:
        # ie/ien/ieh vs io/ion/ioh
        self.assertEqual(adapt_syllable_for_accent("dio5", "dieziu"), "die5")
        self.assertEqual(adapt_syllable_for_accent("dio5", "tenghai"), "die5")
        self.assertEqual(adapt_syllable_for_accent("die5", "suantau"), "dio5")
        self.assertEqual(adapt_syllable_for_accent("ien7", "dioion"), "ion7")

        # ieng/iek/iem/iep vs iang/iak/iam/iap
        self.assertEqual(adapt_syllable_for_accent("lieng5", "dieziu"), "lieng5")
        self.assertEqual(adapt_syllable_for_accent("lieng5", "suantau"), "liang5")
        self.assertEqual(adapt_syllable_for_accent("niam5", "dieziu"), "niem5")
        self.assertEqual(adapt_syllable_for_accent("niam5", "tenghai"), "niang5")
        self.assertEqual(adapt_syllable_for_accent("niam5", "suantau"), "niam5")

        # ueng/uek -> uang/uak for suantau, tenghai, riaupeng
        self.assertEqual(adapt_syllable_for_accent("hueng5", "dieziu"), "hueng5")
        self.assertEqual(adapt_syllable_for_accent("hueng5", "suantau"), "huang5")

        # gekion -ing/-ik -> -eng/-ek
        self.assertEqual(adapt_syllable_for_accent("tik4", "gekion"), "tek4")
        self.assertEqual(adapt_syllable_for_accent("sing1", "gekion"), "seng1")

        # dioion zero-v invariant
        self.assertEqual(adapt_syllable_for_accent("ghv2", "dioion"), "ghu2")
        self.assertEqual(adapt_syllable_for_accent("dvng5", "dioion"), "dng5")
        self.assertEqual(adapt_syllable_for_accent("vng1", "dioion"), "ng1")

        # tenghai -m/-p -> -ng/-k while preserving syllabic m/mh
        self.assertEqual(adapt_syllable_for_accent("sim1", "tenghai"), "sing1")
        self.assertEqual(adapt_syllable_for_accent("zap8", "tenghai"), "zak8")
        self.assertEqual(adapt_syllable_for_accent("m7", "tenghai"), "m7")

        # Multi-syllable phrase adaptation
        self.assertEqual(adapt_pengim_for_accent("zoi7 sim1 sv7", "tenghai"), "zoi7 sing1 sv7")
        self.assertEqual(adapt_pengim_for_accent("zoi7 sim1 sv7", "dioion"), "zoi7 sim1 su7")


class SourceParserAndMergeTests(unittest.TestCase):
    def test_parsers_for_lpc_clippings_and_openteochew(self) -> None:
        pure_simp = frozenset({"与"})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            # 1. LPC fixture
            lpc = root / "teochew.dict.yaml"
            lpc.write_text(
                "---\nname: teochew\n...\n"
                "□\tx\n"
                "骹\tka1(B)\t# leg\n"
                "乏\thek8(B)\t# tired\n"
                "夗\tug8\n"
                "老君\tlao1 gung1\n"
                "勿愛\tmai3(VC)\t# contraction\n"
                "与\tuv2\n"
                "badrow_no_tab\n"
                "壞\tinvalid9\n",
                encoding="utf-8",
            )
            lpc_chars, lpc_phrases = parse_lpc_dict(lpc, pure_simp)
            self.assertIn(("骹", "ka1", "B", "leg"), lpc_chars)
            self.assertIn(("夗", "uk8", "", ""), lpc_chars)
            self.assertIn(("老君", "lau1 gung1", "", ""), lpc_phrases)
            self.assertIn(("勿愛", "mai3", "C,F", "contraction"), lpc_phrases)
            self.assertFalse(any(t == "与" for t, *_ in lpc_chars))

            # 2. Clippings fixture
            clip_dir = root / "clippings"
            clip_dir.mkdir()
            (clip_dir / "teochew.khau_sek.csv").write_text(
                "latn_norm,han,zh_TW,zh_CN,en\n"
                "san2,㾪,瘦,,\n"
                "a3,䛩|詏,爭辯,,\n"
                "tienn6-m2,丈母,岳母,,\n"
                "bad9,壞,壞,,\n"
                ",empty,,,\n",
                encoding="utf-8",
            )
            c_chars, c_phrases = parse_hokkien_clippings(clip_dir, pure_simp)
            self.assertIn(("㾪", "sang2", "瘦"), c_chars)
            self.assertIn(("詏", "a3", "爭辯"), c_chars)
            self.assertIn(("丈母", "dien6 m2", "岳母"), c_phrases)

            # 3. OpenTeochew fixture
            ot_dir = root / "openteochew"
            ot_dir.mkdir()
            (ot_dir / "teochew_chars.dict.yaml").write_text(
                "---\nname: teochew_chars\n...\n"
                "捔\tkak8\t119\n"
                "与\tur2\t100\n"
                "bad_line\n",
                encoding="utf-8",
            )
            (ot_dir / "teochew.dict.yaml").write_text(
                "---\nname: teochew\n...\n"
                "Palsy.\tkuan3 pien1\t150\n"
                "丈母\ttienn6 m2\t105\n"
                "少見詞\tsiau2 kinn3 sur5\t100\n"
                "一二三四五\tit4 ji6 sann1 si3 ngou6\t120\n",
                encoding="utf-8",
            )
            ot_chars, ot_phrases = parse_openteochew_dicts(ot_dir, pure_simp, min_phrase_weight=102)
            self.assertEqual(ot_chars, [("捔", "gak8", 119)])
            self.assertEqual(ot_phrases, [("丈母", "dien6 m2", 105)])

    def test_merge_sources_end_to_end_and_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data_dir = root / "data"
            write_tsv(
                data_dir / "characters.tsv",
                CHAR_COLUMNS,
                [
                    LexiconEntry("䘼", "ng2", "suantau", source="dieghv-ext"),
                    LexiconEntry("丈", "dien6", "dieziu,tenghai", source="dieghv"),
                    LexiconEntry("丈", "dion6", "suantau,riaupeng,gekion,dioion", source="dieghv"),
                    LexiconEntry("母", "m2", "all", source="dieghv"),
                    LexiconEntry("食", "ziah8", "all", source="dieghv"),
                    LexiconEntry("飯", "bung7", "all", source="dieghv"),
                ],
            )
            write_tsv(
                data_dir / "phrases.tsv",
                PHRASE_COLUMNS,
                [
                    LexiconEntry("食飯", "ziah8 bung7", "all", layer="C", weight="200", source="community"),
                ],
            )

            lpc = root / "lpc.dict.yaml"
            lpc.write_text(
                "---\nname: teochew\n...\n"
                "骹\tka1(B)\t# leg\n"
                "食飯\tziah8 bung7\n",  # already exists -> preserved untouched
                encoding="utf-8",
            )
            clip_dir = root / "clippings"
            clip_dir.mkdir()
            (clip_dir / "teochew.khau_sek.csv").write_text(
                "latn_norm,han,zh_TW,zh_CN,en\n"
                "ng2,䘼,袖子,,\n"
                "tienn6-m2,丈母,岳母,,\n"
                "khng3-ka1,無字詞,missing char,,\n",
                encoding="utf-8",
            )
            ot_dir = root / "ot"
            ot_dir.mkdir()
            (ot_dir / "teochew_chars.dict.yaml").write_text(
                "---\nname: teochew_chars\n...\n"
                "捔\tkak8\t119\n"
                "母\tbho2\t100\n",  # existing char -> skipped by OpenTeochew
                encoding="utf-8",
            )
            (ot_dir / "teochew.dict.yaml").write_text(
                "---\nname: teochew\n...\n"
                "丈母\ttienn6 m2\t105\n",
                encoding="utf-8",
            )

            # Dry run leaves files untouched
            dry = merge_sources(
                data_dir=data_dir,
                config_dir=CONFIG_DIR,
                lpc_dict=lpc,
                clippings_dir=clip_dir,
                openteochew_dir=ot_dir,
                dry_run=True,
            )
            self.assertEqual(dry["added_unique_chars"], 2)  # 骹, 捔
            self.assertEqual(dry["added_unique_phrases"], 1)  # 丈母 (無字詞 skipped due to missing chars)
            self.assertEqual(len(load_tsv(data_dir / "characters.tsv", CHAR_COLUMNS)), 6)

            # Real merge via CLI
            stdout = io.StringIO()
            with (
                mock.patch.object(
                    sys,
                    "argv",
                    [
                        "import_lexicon.py",
                        "--data-dir", str(data_dir),
                        "--config-dir", str(CONFIG_DIR),
                        "--lpc-dict", str(lpc),
                        "--clippings-dir", str(clip_dir),
                        "--openteochew-dir", str(ot_dir),
                    ],
                ),
                contextlib.redirect_stdout(stdout),
            ):
                rc = import_lexicon.main()
            self.assertEqual(rc, 0)
            self.assertIn("+2 unique chars", stdout.getvalue())

            errors, warnings = validate_dataset(data_dir, CONFIG_DIR)
            self.assertEqual(errors, [])
            self.assertEqual(warnings, [])

            chars = {(e.text, e.pengim): e for e in load_tsv(data_dir / "characters.tsv", CHAR_COLUMNS)}
            self.assertEqual(chars[("䘼", "ng2")].accents, "all")
            self.assertEqual(chars[("䘼", "ng2")].note, "袖子")
            self.assertNotIn(("母", "bho2"), chars)
            self.assertIn(("骹", "ka1"), chars)
            self.assertIn(("捔", "gak8"), chars)

            phrases = {(e.text, e.pengim): e for e in load_tsv(data_dir / "phrases.tsv", PHRASE_COLUMNS)}
            self.assertEqual(phrases[("丈母", "dien6 m2")].accents, "dieziu,tenghai")
            self.assertEqual(phrases[("丈母", "dion6 m2")].accents, "suantau,riaupeng,gekion,dioion")
            self.assertEqual(phrases[("食飯", "ziah8 bung7")].source, "community")


if __name__ == "__main__":
    unittest.main()
