"""Unit, orthography regression, and integration tests for scripts/build.py."""

from __future__ import annotations

import contextlib
import hashlib
import io
import re
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import build
from build import (
    adapt_coda_merger,
    build_all,
    format_dict_code,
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
            _, pattern, repl, _ = rule.split("/")
            py_pattern = pattern.replace(r"\<", r"\b")
            py_repl = re.sub(r"\$(\d)", r"\\\1", repl)
            result = re.sub(py_pattern, py_repl, result)
        elif rule.startswith("xlit/"):
            _, src, dst, _ = rule.split("/")
            result = result.translate(str.maketrans(src, dst))
    return result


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

    def test_render_schema_yaml_prism_coda_mergers_and_alphabet(self) -> None:
        # Primary pengim schema omits prism and includes coda mergers for dieziu
        primary = render_schema_yaml(self.accents["dieziu"], self.frontends["pengim"], "v0.1.0")
        self.assertIn("schema_id: dieziu\n", primary)
        self.assertIn("dictionary: dieziu\n", primary)
        self.assertNotIn("  prism:", primary)
        self.assertIn("alphabet: zyxwvutsrqponmlkjihgfedcba\n", primary)
        self.assertIn("- derive/em/eng/", primary)
        self.assertIn("- derive/ep/ek/", primary)
        self.assertIn("comment_format: &comment_rules", primary)
        self.assertIn("comment_format: *comment_rules", primary)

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
        custom = render_default_custom_yaml(["dieziu", "dieziu_60"], "潮州 / Teochew")
        self.assertIn("潮州 / Teochew", custom)
        self.assertIn("    - schema: dieziu\n", custom)
        self.assertIn("    - schema: dieziu_60\n", custom)

        install = render_install_txt("潮州 (Teochew)", "v0.1.0", ["dieziu", "dieziu_60"])
        self.assertIn("潮州 (Teochew)", install)
        self.assertIn("v0.1.0", install)
        self.assertIn("dieziu, dieziu_60", install)
        self.assertIn("快速安裝（中文）", install)
        self.assertIn("Quick Install (English)", install)


class FrontendOrthographyTests(unittest.TestCase):
    """Execute actual Rime rules from config/frontends.json to guard against regex regressions."""

    def setUp(self) -> None:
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

            stats = build_all(
                data_dir=DATA_DIR,
                config_dir=CONFIG_DIR,
                out_dir=out_dir,
                release_dir=rel_dir,
                version="v0.1.0-test",
            )
            self.assertEqual(stats, {"dicts": 6, "schemas": 24, "zips": 7})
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

            # Regional phonological spot-checks in compiled dictionaries
            dieziu_dict = (out_dir / "dieziu.dict.yaml").read_text(encoding="utf-8")
            self.assertIn("潮\tdie5\n", dieziu_dict)
            self.assertIn("語\tghv2\n", dieziu_dict)
            self.assertIn("囥\tkng3(CB)\n", dieziu_dict)
            self.assertIn("貼\tdah4(C)\n", dieziu_dict)
            self.assertIn("潮州\tdie5 ziu1(C)\t200\n", dieziu_dict)

            suantau_dict = (out_dir / "suantau.dict.yaml").read_text(encoding="utf-8")
            self.assertIn("潮\tdio5\n", suantau_dict)
            self.assertNotIn("潮\tdie5\n", suantau_dict)

            gekion_dict = (out_dir / "gekion.dict.yaml").read_text(encoding="utf-8")
            self.assertIn("𨑨迌\ttek4 to5(CB)\t200\n", gekion_dict)
            self.assertNotIn("𨑨迌\ttik4 to5", gekion_dict)

            # Teoyeo (dioion) phonological invariant: zero 'v' vowels across all dict entries
            dioion_dict = (out_dir / "dioion.dict.yaml").read_text(encoding="utf-8")
            self.assertIn("語\tghu2\n", dioion_dict)
            self.assertNotIn("語\tghv2\n", dioion_dict)
            body = dioion_dict.split("\n...\n", 1)[1]
            for line in body.splitlines():
                if not line or line.startswith("#"):
                    continue
                code = line.split("\t")[1]
                self.assertNotIn("v", code, f"dioion must not contain vowel 'v': {line!r}")

            # Verify all 7 flat ZIP bundles and SHA256SUMS.txt cryptographic integrity
            sums_lines = (rel_dir / "SHA256SUMS.txt").read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(sums_lines), 7)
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

            # Spot-check per-accent ZIP contents & traditional name inside INSTALL.txt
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
                        "default.custom.yaml",
                        "INSTALL.txt",
                        "LICENSE",
                    },
                )
                install_txt = zf.read("INSTALL.txt").decode("utf-8")
                self.assertIn("潮州 (Teochew)", install_txt)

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
            self.assertIn("6 dicts, 24 schemas", stdout.getvalue())
            self.assertEqual(len(list(out_dir.glob("*.dict.yaml"))), 6)
            self.assertEqual(len(list(out_dir.glob("*.schema.yaml"))), 24)
            header = (out_dir / "dieziu.dict.yaml").read_text(encoding="utf-8")
            self.assertRegex(header, r'version: "\d{4}\.\d{2}\.\d{2}"')


if __name__ == "__main__":
    unittest.main()
