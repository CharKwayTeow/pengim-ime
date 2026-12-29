"""Unit, orthography regression, and integration tests for scripts/build.py."""

from __future__ import annotations

import contextlib
import hashlib
import io
import re
import stat
import struct
import sys
import tempfile
import unittest
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import build
from build import (
    ZIP_DOS_UTC_OFFSET,
    ZIP_EXTENDED_TIMESTAMP_ID,
    ZIP_UT_CLOCK_SKEW_BUFFER,
    adapt_coda_merger,
    adapt_rule_for_tones,
    build_all,
    format_dict_code,
    make_zip_info,
    render_default_custom_yaml,
    render_dict_yaml,
    render_install_txt,
    render_schema_yaml,
    sha256_file,
)
from common import (
    CHAR_COLUMNS,
    CONFIG_DIR,
    DATA_DIR,
    PHRASE_COLUMNS,
    LexiconEntry,
    load_accents,
    load_frontends,
    write_tsv,
)


def _apply_rime_rules(text: str, rules: list[str]) -> str:
    """Execute real Rime xform/xlit rules from config/frontends.json in Python."""
    result = text
    for rule in rules:
        if rule.startswith("xform/"):
            _, pattern, repl, _ = rule.split("/", 3)
            py_pattern = pattern.replace(r"\<", r"\b")
            py_repl = re.sub(r"\$(\d)", r"\\\1", repl)
            result = re.sub(py_pattern, py_repl, result)
        elif rule.startswith("xlit/"):
            _, src, dst, _ = rule.split("/", 3)
            result = result.translate(str.maketrans(src, dst))
    return result


def _simulate_speller_algebra(code: str, schema_yaml: str) -> set[str]:
    """Simulate Rime speller/algebra (xform, derive, abbrev) lines from a rendered schema."""
    in_algebra = False
    rules: list[str] = []
    for line in schema_yaml.splitlines():
        if line.strip() == "algebra:":
            in_algebra = True
            continue
        if in_algebra:
            if line and not line.startswith("    "):
                break
            stripped = line.strip()
            if stripped.startswith("- "):
                rules.append(stripped[2:])

    forms: set[str] = {code}
    for rule in rules:
        if rule.startswith(("xform/", "derive/", "abbrev/")):
            op, pattern, repl, _ = rule.split("/", 3)
            py_repl = re.sub(r"\$(\d)", r"\\\1", repl)
            next_forms: set[str] = set()
            for f in forms:
                subbed = re.sub(pattern, py_repl, f)
                if op == "xform":
                    next_forms.add(subbed)
                else:
                    next_forms.add(f)
                    if subbed != f:
                        next_forms.add(subbed)
            forms = next_forms
    return forms


class BuildUnitTests(unittest.TestCase):
    def setUp(self) -> None:
        self.accents = {a["id"]: a for a in load_accents(CONFIG_DIR)}
        self.frontends = {f["id"]: f for f in load_frontends(CONFIG_DIR)}

    def test_format_dict_code(self) -> None:
        self.assertEqual(format_dict_code(LexiconEntry("潮", "die5", "all")), "die5")
        self.assertEqual(
            format_dict_code(LexiconEntry("分", "bung1", "all", layer="C")),
            "bung1(C)",
        )
        self.assertEqual(
            format_dict_code(LexiconEntry("食飯", "ziah8 bung7", "all", layer="C,B")),
            "ziah8 bung7(CB)",
        )

    def test_adapt_coda_merger(self) -> None:
        self.assertEqual(adapt_coda_merger(["am", "ang"], "pk"), ("am", "ang"))
        self.assertEqual(adapt_coda_merger(["ep", "ek"], "pk"), ("ep", "ek"))
        self.assertEqual(adapt_coda_merger(["am", "ang"], "bg_ee"), ("am", "ang"))
        self.assertEqual(adapt_coda_merger(["ap", "ak"], "bg_ee"), ("ab", "ag"))
        self.assertEqual(adapt_coda_merger(["em", "eng"], "bg_ee"), ("eem", "eeng"))
        self.assertEqual(adapt_coda_merger(["ep", "ek"], "bg_ee"), ("eeb", "eeg"))
        self.assertEqual(adapt_coda_merger(["ip", "ik"], "bg_ee"), ("ib", "ig"))

    def test_adapt_rule_for_tones(self) -> None:
        self.assertEqual(adapt_rule_for_tones("xform/p$/b/"), "xform/p([1-8]?)$/b$1/")
        self.assertEqual(adapt_rule_for_tones("xform/k$/g/"), "xform/k([1-8]?)$/g$1/")
        self.assertEqual(
            adapt_rule_for_tones("xform/(^|[^aeiou])ng(h?)$/$1en$2/"),
            "xform/(^|[^aeiou])ng(h?)([1-8]?)$/$1en$2$3/",
        )
        self.assertEqual(
            adapt_rule_for_tones("derive/^(.+)h$/$1/"),
            "derive/^(.+)h([1-8]?)$/$1$2/",
        )
        # Non-end-anchored and abbrev rules remain untouched
        self.assertEqual(adapt_rule_for_tones("xform/au/ao/"), "xform/au/ao/")
        self.assertEqual(adapt_rule_for_tones("abbrev/^([a-z]).+$/$1/"), "abbrev/^([a-z]).+$/$1/")

    def test_render_dict_yaml_headers_weights_and_sections(self) -> None:
        rendered = render_dict_yaml(
            self.accents["dieziu"],
            char_entries=[
                LexiconEntry("潮", "die5", "dieziu,tenghai"),
                LexiconEntry("囥", "kng3", "all", layer="C,B", weight="150"),
            ],
            phrase_entries=[
                LexiconEntry("食飯", "ziah8 bung7", "all", layer="C", weight="200"),
            ],
            version="v0.1.0",
        )
        self.assertIn("潮語拼音·潮州 (Teochew)", rendered)
        self.assertIn("name: dieziu", rendered)
        self.assertIn('version: "v0.1.0"', rendered)
        self.assertIn("use_preset_vocabulary: true", rendered)
        self.assertIn("潮\tdie5\n", rendered)
        self.assertIn("囥\tkng3(CB)\t150\n", rendered)
        self.assertIn("# Teochew phrases (潮語詞彙)\n", rendered)
        self.assertIn("食飯\tziah8 bung7(C)\t200\n", rendered)

        # No phrases -> phrase section omitted
        no_phrases = render_dict_yaml(
            self.accents["suantau"],
            char_entries=[LexiconEntry("潮", "dio5", "suantau")],
            phrase_entries=[],
            version="v0.1.0",
        )
        self.assertIn("潮語拼音·汕頭 (Swatow)", no_phrases)
        self.assertNotIn("# Teochew phrases", no_phrases)

    def test_render_schema_yaml_standard_and_tone_variants(self) -> None:
        # Primary toneless schema omits prism and initials, strips tones with xform
        primary = render_schema_yaml(self.accents["dieziu"], self.frontends["pengim"], "v0.1.0")
        self.assertIn("schema_id: dieziu\n", primary)
        self.assertIn("dictionary: dieziu\n", primary)
        self.assertNotIn("  prism:", primary)
        self.assertNotIn("  initials:", primary)
        self.assertIn("alphabet: zyxwvutsrqponmlkjihgfedcba\n", primary)
        self.assertIn("- xform/[1-8]//", primary)
        self.assertIn("- derive/em/eng/", primary)
        self.assertIn("- derive/ep/ek/", primary)
        self.assertIn("comment_format: &comment_rules", primary)
        self.assertIn("comment_format: *comment_rules", primary)

        # Tone-enabled variant includes digits 1-8, initials a-z, prism, and derive/[1-8]//
        primary_tone = render_schema_yaml(
            self.accents["dieziu"], self.frontends["pengim"], "v0.1.0", with_tones=True
        )
        self.assertIn("schema_id: dieziu_tone\n", primary_tone)
        self.assertIn("name: 潮語拼音·潮州（帶調）\n", primary_tone)
        self.assertIn("  prism: dieziu_tone\n", primary_tone)
        self.assertIn("alphabet: zyxwvutsrqponmlkjihgfedcba12345678\n", primary_tone)
        self.assertIn("initials: zyxwvutsrqponmlkjihgfedcba\n", primary_tone)
        self.assertIn("- derive/[1-8]//", primary_tone)
        self.assertNotIn("- xform/[1-8]//", primary_tone)

        # Secondary frontend (_60) sets prism and adapts coda mergers to bg_ee
        gd60 = render_schema_yaml(self.accents["dieziu"], self.frontends["gd60"], "v0.1.0")
        self.assertIn("schema_id: dieziu_60\n", gd60)
        self.assertIn("  prism: dieziu_60\n", gd60)
        self.assertIn("- derive/eem/eeng/", gd60)
        self.assertIn("- derive/eeb/eeg/", gd60)

        # Accent with no coda mergers omits fuzzy coda merger block
        tenghai = render_schema_yaml(self.accents["tenghai"], self.frontends["pengim"], "v0.1.0")
        self.assertNotIn("針對新派的模糊音", tenghai)

    def test_render_default_custom_and_install_txt(self) -> None:
        custom = render_default_custom_yaml(["dieziu", "dieziu_tone"], "潮州 / Teochew")
        self.assertIn("潮州 / Teochew", custom)
        self.assertIn("    - schema: dieziu\n", custom)
        self.assertIn("    - schema: dieziu_tone\n", custom)

        install = render_install_txt("潮州 (Teochew)", "v0.1.0", ["dieziu", "dieziu_tone"])
        self.assertIn("潮州 (Teochew)", install)
        self.assertIn("v0.1.0", install)
        self.assertIn("dieziu, dieziu_tone", install)
        self.assertIn("聲調輸入選項", install)
        self.assertIn("快速安裝（中文）", install)
        self.assertIn("Quick Install (English)", install)

    def test_make_zip_info_timezone_safe_timestamps(self) -> None:
        # 2026-12-28 22:41:13 UTC (odd second tests DOS 2-second rounding)
        build_utc = datetime(2026, 12, 28, 22, 41, 13, tzinfo=timezone.utc)
        info = make_zip_info("dieziu.schema.yaml", build_utc)

        self.assertEqual(info.filename, "dieziu.schema.yaml")
        self.assertEqual(info.compress_type, zipfile.ZIP_DEFLATED)
        self.assertEqual(info.create_system, 3)
        self.assertEqual(info.external_attr, (stat.S_IFREG | 0o644) << 16)

        # DOS timestamp must be 14h behind UTC and even-second aligned
        expected_dos = build_utc - ZIP_DOS_UTC_OFFSET
        self.assertEqual(
            info.date_time,
            (
                expected_dos.year,
                expected_dos.month,
                expected_dos.day,
                expected_dos.hour,
                expected_dos.minute,
                expected_dos.second & ~1,
            ),
        )
        # Even if interpreted as local time in UTC-12 (westernmost timezone),
        # extracted mtime must remain strictly in the past relative to build_utc.
        utc_minus_12 = timezone(timedelta(hours=-12))
        extracted_in_utc_minus_12 = datetime(*info.date_time, tzinfo=utc_minus_12)
        self.assertLess(extracted_in_utc_minus_12, build_utc)

        # Info-ZIP 0x5455 UTC extended timestamp carries build_utc - 5m
        header_id, size, flags, unix_ts = struct.unpack("<HHBI", info.extra)
        self.assertEqual(header_id, ZIP_EXTENDED_TIMESTAMP_ID)
        self.assertEqual(size, 5)
        self.assertEqual(flags, 1)
        self.assertEqual(unix_ts, int((build_utc - ZIP_UT_CLOCK_SKEW_BUFFER).timestamp()))

        # Non-UTC aware and naive datetimes normalize identically to UTC
        pst = timezone(timedelta(hours=-8))
        info_from_pst = make_zip_info("dieziu.schema.yaml", build_utc.astimezone(pst))
        info_from_naive = make_zip_info("dieziu.schema.yaml", build_utc.replace(tzinfo=None))
        self.assertEqual(info_from_pst.date_time, info.date_time)
        self.assertEqual(info_from_pst.extra, info.extra)
        self.assertEqual(info_from_naive.date_time, info.date_time)
        self.assertEqual(info_from_naive.extra, info.extra)


class FrontendOrthographyTests(unittest.TestCase):
    """Execute actual Rime rules from config/frontends.json to guard against regex regressions."""

    def setUp(self) -> None:
        self.accents = {a["id"]: a for a in load_accents(CONFIG_DIR)}
        self.frontends = {f["id"]: f for f in load_frontends(CONFIG_DIR)}

    def _run_comment(self, fe_id: str, code: str) -> str:
        return _apply_rime_rules(code, self.frontends[fe_id]["comment_format"])

    def _run_speller_transform(self, fe_id: str, code: str) -> str:
        stripped = re.sub(r"\([A-Z]+\)", "", code)
        stripped = re.sub(r"[1-8]", "", stripped)
        return _apply_rime_rules(stripped, self.frontends[fe_id]["transform_algebra"])

    def test_pengim_comment_format(self) -> None:
        self.assertEqual(self._run_comment("pengim", "dan3"), "daⁿ³")
        self.assertEqual(self._run_comment("pengim", "bung1(C)"), "bung¹【白】")
        self.assertEqual(self._run_comment("pengim", "ga1 gi7 nang5(CJ)"), "ga¹ gi⁷ nang⁵【白借】")
        self.assertEqual(self._run_comment("pengim", "hng5"), "hng⁵")

    def test_gd60_comment_and_transform_fix_issue_13(self) -> None:
        """Regression test for dieghv Issue #13: êng must stay êng, not êen."""
        self.assertNotIn("[^aeêiou]", "\n".join(self.frontends["gd60"]["comment_format"]))
        self.assertEqual(self._run_comment("gd60", "eng1"), "êng¹")
        self.assertEqual(self._run_comment("gd60", "dvng5"), "deng⁵")
        self.assertEqual(self._run_comment("gd60", "hng5"), "hen⁵")
        self.assertEqual(self._run_comment("gd60", "ng5"), "en⁵")
        self.assertEqual(self._run_comment("gd60", "ngh4"), "enh⁴")
        self.assertEqual(self._run_comment("gd60", "tiep4(L)"), "tiêb⁴【文】")
        self.assertEqual(self._run_comment("gd60", "bak4"), "bag⁴")
        self.assertEqual(self._run_comment("gd60", "sau3"), "sao³")

        # Typing transform_algebra checks
        self.assertEqual(self._run_speller_transform("gd60", "eng1"), "eeng")
        self.assertEqual(self._run_speller_transform("gd60", "dvng5"), "deng")
        self.assertEqual(self._run_speller_transform("gd60", "hng5"), "hen")
        self.assertEqual(self._run_speller_transform("gd60", "ng5"), "en")
        self.assertEqual(self._run_speller_transform("gd60", "ngh4"), "enh")
        self.assertEqual(self._run_speller_transform("gd60", "tiep4(L)"), "tieeb")
        self.assertEqual(self._run_speller_transform("gd60", "bak4"), "bag")

    def test_mtr_comment_and_transform(self) -> None:
        self.assertEqual(self._run_comment("mtr", "die5"), "tie⁵")
        self.assertEqual(self._run_comment("mtr", "ziah8"), "tsiah⁸")
        self.assertEqual(self._run_comment("mtr", "cng1"), "tshng¹")
        self.assertEqual(self._run_comment("mtr", "ghv2"), "gur²")
        self.assertEqual(self._run_comment("mtr", "bhou5"), "bou⁵")
        self.assertEqual(self._run_comment("mtr", "riong5"), "jiong⁵")
        self.assertEqual(self._run_comment("mtr", "dan3"), "taⁿ³")
        self.assertEqual(self._run_comment("mtr", "pua3"), "phua³")
        self.assertEqual(self._run_comment("mtr", "bung1(C)"), "pung¹【白】")

        self.assertEqual(self._run_speller_transform("mtr", "die5"), "tie")
        self.assertEqual(self._run_speller_transform("mtr", "bhou5"), "bou")
        self.assertEqual(self._run_speller_transform("mtr", "ghv2"), "gur")
        self.assertEqual(self._run_speller_transform("mtr", "ziah8"), "tsiah")
        self.assertEqual(self._run_speller_transform("mtr", "cng1"), "tshng")

    def test_ggn_comment_and_transform_preserve_syllabic_en(self) -> None:
        """Nasalization superscript must run before syllabic ng->en so hng5 -> hen⁵, not heⁿ⁵."""
        self.assertEqual(self._run_comment("ggn", "hng5"), "hen⁵")
        self.assertEqual(self._run_comment("ggn", "ng5"), "en⁵")
        self.assertEqual(self._run_comment("ggn", "ngh4"), "enh⁴")
        self.assertEqual(self._run_comment("ggn", "dan3"), "daⁿ³")
        self.assertEqual(self._run_comment("ggn", "ziah8"), "jiah⁸")
        self.assertEqual(self._run_comment("ggn", "cng1"), "chen¹")
        self.assertEqual(self._run_comment("ggn", "ghv2"), "gheu²")
        self.assertEqual(self._run_comment("ggn", "riong5"), "yiong⁵")
        self.assertEqual(self._run_comment("ggn", "sau3"), "sao³")
        self.assertEqual(self._run_comment("ggn", "ga1 gi7 nang5(CJ)"), "ga¹ gi⁷ nang⁵【白借】")

        self.assertEqual(self._run_speller_transform("ggn", "hng5"), "hen")
        self.assertEqual(self._run_speller_transform("ggn", "cng1"), "chen")
        self.assertEqual(self._run_speller_transform("ggn", "ziah8"), "jiah")
        self.assertEqual(self._run_speller_transform("ggn", "ghv2"), "gheu")

    def test_tone_enabled_speller_algebra_all_4_frontends(self) -> None:
        """Verify *_tone schemas accept BOTH with-tone and toneless spellings + fuzzy rules."""
        pengim_tone = render_schema_yaml(self.accents["dieziu"], self.frontends["pengim"], "v1", with_tones=True)
        ziah_forms = _simulate_speller_algebra("ziah8(C)", pengim_tone)
        self.assertTrue({"ziah8", "zia8", "jiah8", "ziah", "zia", "z"}.issubset(ziah_forms))

        gd60_tone = render_schema_yaml(self.accents["dieziu"], self.frontends["gd60"], "v1", with_tones=True)
        tiep_forms = _simulate_speller_algebra("tiep4(L)", gd60_tone)
        self.assertTrue({"tieeb4", "tieeg4", "tivb4", "tieeb", "tieeg", "tivb", "t"}.issubset(tiep_forms))
        hng_forms = _simulate_speller_algebra("hng5", gd60_tone)
        self.assertTrue({"hen5", "hen", "he5", "he"}.issubset(hng_forms))

        mtr_tone = render_schema_yaml(self.accents["dieziu"], self.frontends["mtr"], "v1", with_tones=True)
        ghv_forms = _simulate_speller_algebra("ghv2", mtr_tone)
        self.assertTrue({"gur2", "gv2", "gur", "gv", "g"}.issubset(ghv_forms))

        ggn_tone = render_schema_yaml(self.accents["dieziu"], self.frontends["ggn"], "v1", with_tones=True)
        ggn_hng_forms = _simulate_speller_algebra("hng5", ggn_tone)
        self.assertTrue({"hen5", "hen", "he5", "he"}.issubset(ggn_hng_forms))


class BuildIntegrationTests(unittest.TestCase):
    def test_build_refuses_invalid_dataset(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_data = Path(tmp) / "data"
            write_tsv(
                tmp_data / "characters.tsv",
                CHAR_COLUMNS,
                [LexiconEntry("食", "ziah7", "all")],
            )
            write_tsv(tmp_data / "phrases.tsv", PHRASE_COLUMNS, [])
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                with self.assertRaises(RuntimeError):
                    build_all(
                        data_dir=tmp_data,
                        config_dir=CONFIG_DIR,
                        out_dir=Path(tmp) / "rime",
                    )
            self.assertIn("ERROR:", stderr.getvalue())

    def test_full_build_regional_phonology_and_release_zips(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "rime"
            rel_dir = Path(tmp) / "releases"
            # Plant stale files in both out_dir and release_dir to confirm build_all cleans them
            out_dir.mkdir(parents=True)
            (out_dir / "stale.yaml").write_text("stale", encoding="utf-8")
            rel_dir.mkdir(parents=True)
            (rel_dir / "stale.zip").write_text("stale", encoding="utf-8")

            before_build_utc = datetime.now(timezone.utc)
            stats = build_all(
                data_dir=DATA_DIR,
                config_dir=CONFIG_DIR,
                out_dir=out_dir,
                release_dir=rel_dir,
                version="v0.1.0-test",
            )
            after_build_utc = datetime.now(timezone.utc)
            self.assertEqual(stats, {"dicts": 6, "schemas": 48, "zips": 7})
            self.assertFalse((out_dir / "stale.yaml").exists())
            self.assertFalse((rel_dir / "stale.zip").exists())

            # Verify traditional accent names appear in every generated dict header
            expected_en = {
                "dieziu": "Teochew",
                "suantau": "Swatow",
                "tenghai": "Tenghai",
                "riaupeng": "Jaopeng",
                "gekion": "Kityang",
                "dioion": "Teoyeo",
            }
            for aid, en_name in expected_en.items():
                text = (out_dir / f"{aid}.dict.yaml").read_text(encoding="utf-8")
                self.assertIn(f"({en_name})", text)

            # Regional phonological spot-checks in compiled dictionaries (incl. newly imported entries)
            dieziu_dict = (out_dir / "dieziu.dict.yaml").read_text(encoding="utf-8")
            self.assertIn("潮\tdie5\n", dieziu_dict)
            self.assertIn("語\tghv2\n", dieziu_dict)
            self.assertIn("囥\tkng3(CB)\n", dieziu_dict)
            self.assertIn("貼\tdah4(C)\n", dieziu_dict)
            self.assertIn("骹\tka1(B)\n", dieziu_dict)
            self.assertIn("潮州\tdie5 ziu1(C)\t200\n", dieziu_dict)
            self.assertIn("㩼心事\tzoi7 sim1 sv7\t100\n", dieziu_dict)

            suantau_dict = (out_dir / "suantau.dict.yaml").read_text(encoding="utf-8")
            self.assertIn("潮\tdio5\n", suantau_dict)
            self.assertNotIn("潮\tdie5\n", suantau_dict)

            tenghai_dict = (out_dir / "tenghai.dict.yaml").read_text(encoding="utf-8")
            self.assertIn("㩼心事\tzoi7 sing1 sv7\t100\n", tenghai_dict)

            gekion_dict = (out_dir / "gekion.dict.yaml").read_text(encoding="utf-8")
            self.assertIn("𨑨迌\ttek4 to5(CB)\t200\n", gekion_dict)
            self.assertNotIn("𨑨迌\ttik4 to5", gekion_dict)

            # Teoyeo (dioion) phonological invariant: zero 'v' vowels across all dict entries
            dioion_dict = (out_dir / "dioion.dict.yaml").read_text(encoding="utf-8")
            self.assertIn("語\tghu2\n", dioion_dict)
            self.assertNotIn("語\tghv2\n", dioion_dict)
            self.assertIn("㩼心事\tzoi7 sim1 su7\t100\n", dioion_dict)
            body = dioion_dict.split("\n...\n", 1)[1]
            for line in body.splitlines():
                if not line or line.startswith("#"):
                    continue
                code = line.split("\t")[1]
                self.assertNotIn("v", code, f"dioion must not contain vowel 'v': {line!r}")

            # Verify all 7 flat ZIP bundles and SHA256SUMS.txt cryptographic integrity
            sums_lines = (rel_dir / "SHA256SUMS.txt").read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(sums_lines), 7)
            utc_minus_12 = timezone(timedelta(hours=-12))
            for line in sums_lines:
                digest, zip_name = line.split("  ", 1)
                zip_path = rel_dir / zip_name
                self.assertTrue(zip_path.exists())
                self.assertEqual(digest, sha256_file(zip_path))
                self.assertEqual(
                    digest,
                    hashlib.sha256(zip_path.read_bytes()).hexdigest(),
                )
                with zipfile.ZipFile(zip_path) as zf:
                    names = set(zf.namelist())
                    self.assertTrue(all("/" not in n for n in names), f"Non-flat ZIP: {zip_name}")
                    self.assertIn("default.custom.yaml", names)
                    self.assertIn("INSTALL.txt", names)
                    self.assertIn("LICENSE", names)
                    for info in zf.infolist():
                        self.assertEqual(info.compress_type, zipfile.ZIP_DEFLATED)
                        # Naive DOS timestamp must never land in the future, even in UTC-12
                        dos_in_utc_minus_12 = datetime(*info.date_time, tzinfo=utc_minus_12)
                        self.assertLess(dos_in_utc_minus_12, before_build_utc)
                        # Info-ZIP 0x5455 UTC extended timestamp must exist and be strictly <= build time
                        self.assertEqual(len(info.extra), 9)
                        header_id, size, flags, unix_ts = struct.unpack("<HHBI", info.extra)
                        self.assertEqual(header_id, ZIP_EXTENDED_TIMESTAMP_ID)
                        self.assertEqual(size, 5)
                        self.assertEqual(flags, 1)
                        self.assertLessEqual(
                            unix_ts, int((after_build_utc - ZIP_UT_CLOCK_SKEW_BUFFER).timestamp())
                        )
                        self.assertGreaterEqual(
                            unix_ts, int((before_build_utc - ZIP_UT_CLOCK_SKEW_BUFFER).timestamp()) - 1
                        )

            # Spot-check per-accent ZIP contents (4 standard + 4 tone schemas) & traditional name
            dz_zip = rel_dir / "pengim-ime-v0.1.0-test-dieziu.zip"
            with zipfile.ZipFile(dz_zip) as zf:
                names = set(zf.namelist())
                self.assertEqual(
                    names,
                    {
                        "dieziu.dict.yaml",
                        "dieziu.schema.yaml",
                        "dieziu_60.schema.yaml",
                        "dieziu_mtr.schema.yaml",
                        "dieziu_ggn.schema.yaml",
                        "dieziu_tone.schema.yaml",
                        "dieziu_60_tone.schema.yaml",
                        "dieziu_mtr_tone.schema.yaml",
                        "dieziu_ggn_tone.schema.yaml",
                        "default.custom.yaml",
                        "INSTALL.txt",
                        "LICENSE",
                    },
                )
                install_txt = zf.read("INSTALL.txt").decode("utf-8")
                self.assertIn("潮州 (Teochew)", install_txt)
                self.assertIn("dieziu_tone", install_txt)

    def test_release_zips_reproducible_with_fixed_build_time(self) -> None:
        fixed_time = datetime(2026, 12, 28, 22, 41, 12, tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as tmp:
            tmp_data = Path(tmp) / "data"
            write_tsv(
                tmp_data / "characters.tsv",
                CHAR_COLUMNS,
                [LexiconEntry("潮", "die5", "all")],
            )
            write_tsv(tmp_data / "phrases.tsv", PHRASE_COLUMNS, [])

            rel_a = Path(tmp) / "rel_a"
            rel_b = Path(tmp) / "rel_b"
            build_all(
                data_dir=tmp_data,
                config_dir=CONFIG_DIR,
                out_dir=Path(tmp) / "out_a",
                release_dir=rel_a,
                version="v0.1.1-test",
                build_time=fixed_time,
            )
            build_all(
                data_dir=tmp_data,
                config_dir=CONFIG_DIR,
                out_dir=Path(tmp) / "out_b",
                release_dir=rel_b,
                version="v0.1.1-test",
                build_time=fixed_time,
            )
            self.assertEqual(
                (rel_a / "SHA256SUMS.txt").read_text(encoding="utf-8"),
                (rel_b / "SHA256SUMS.txt").read_text(encoding="utf-8"),
            )

    def test_cli_main_builds_without_release_zips_and_default_version(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "rime"
            stdout = io.StringIO()
            with (
                mock.patch.object(
                    sys,
                    "argv",
                    ["build.py", "--out-dir", str(out_dir)],
                ),
                contextlib.redirect_stdout(stdout),
            ):
                rc = build.main()
            self.assertEqual(rc, 0)
            self.assertIn("6 dicts, 48 schemas", stdout.getvalue())
            self.assertEqual(len(list(out_dir.glob("*.dict.yaml"))), 6)
            self.assertEqual(len(list(out_dir.glob("*.schema.yaml"))), 48)
            header = (out_dir / "dieziu.dict.yaml").read_text(encoding="utf-8")
            self.assertRegex(header, r'version: "\d{4}\.\d{2}\.\d{2}"')


if __name__ == "__main__":
    unittest.main()
