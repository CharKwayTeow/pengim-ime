"""Unit and integration tests for scripts/validate.py: config, format, schema rules, --fix, and CLI."""

from __future__ import annotations

import contextlib
import io
import json
import shutil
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
    DATA_DIR,
    PHRASE_COLUMNS,
    LexiconEntry,
    canonical_accent_ids,
    load_tsv,
    write_tsv,
)
import validate
from validate import (
    normalize_entry,
    validate_config,
    validate_dataset,
    validate_file_format,
)


def _write_minimal_dataset(
    data_dir: Path,
    chars: list[LexiconEntry],
    phrases: list[LexiconEntry] | None = None,
) -> None:
    write_tsv(data_dir / "characters.tsv", CHAR_COLUMNS, chars)
    write_tsv(data_dir / "phrases.tsv", PHRASE_COLUMNS, phrases or [])


class ConfigValidationTests(unittest.TestCase):
    def test_real_config_validates_cleanly(self) -> None:
        self.assertEqual(validate_config(CONFIG_DIR), [])

    def test_empty_and_duplicate_config_entries_caught(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp)
            shutil.copy(CONFIG_DIR / "accents.json", cfg / "accents.json")
            shutil.copy(CONFIG_DIR / "frontends.json", cfg / "frontends.json")

            # Empty accents list
            (cfg / "accents.json").write_text(json.dumps({"accents": []}), encoding="utf-8")
            errs = validate_config(cfg)
            self.assertTrue(any("accents list is empty" in e for e in errs))

            # Duplicate accent IDs
            (cfg / "accents.json").write_text(
                json.dumps({"accents": [{"id": "dieziu"}, {"id": "dieziu"}]}),
                encoding="utf-8",
            )
            errs = validate_config(cfg)
            self.assertTrue(any("duplicate accent ids" in e for e in errs))

            # Restore accents; test empty frontends
            shutil.copy(CONFIG_DIR / "accents.json", cfg / "accents.json")
            (cfg / "frontends.json").write_text(json.dumps({"frontends": []}), encoding="utf-8")
            errs = validate_config(cfg)
            self.assertTrue(any("frontends list is empty" in e for e in errs))

            # Duplicate frontend ID and duplicate suffix
            (cfg / "frontends.json").write_text(
                json.dumps(
                    {
                        "frontends": [
                            {"id": "pengim", "suffix": ""},
                            {"id": "pengim", "suffix": ""},
                        ]
                    }
                ),
                encoding="utf-8",
            )
            errs = validate_config(cfg)
            self.assertTrue(any("duplicate frontend ids" in e for e in errs))
            self.assertTrue(any("duplicate frontend suffixes" in e for e in errs))


class FileFormatValidationTests(unittest.TestCase):
    def test_clean_lf_utf8_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "ok.tsv"
            p.write_bytes(b"char\tpengim\n")
            self.assertEqual(validate_file_format(p), [])

    def test_detects_bom_crlf_and_missing_trailing_newline(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bom = Path(tmp) / "bom.tsv"
            bom.write_bytes(b"\xef\xbb\xbfchar\tpengim\n")
            self.assertTrue(any("BOM" in e for e in validate_file_format(bom)))

            crlf = Path(tmp) / "crlf.tsv"
            crlf.write_bytes(b"char\tpengim\r\n")
            self.assertTrue(any("CRLF" in e for e in validate_file_format(crlf)))

            no_nl = Path(tmp) / "no_nl.tsv"
            no_nl.write_bytes(b"char\tpengim")
            self.assertTrue(any("trailing newline" in e for e in validate_file_format(no_nl)))


class DatasetValidationTests(unittest.TestCase):
    def test_real_repository_dataset_has_zero_errors_and_zero_warnings(self) -> None:
        errors, warnings = validate_dataset(DATA_DIR, CONFIG_DIR)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_missing_data_files_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            errors, _ = validate_dataset(Path(tmp), CONFIG_DIR)
            self.assertEqual(len(errors), 2)
            self.assertTrue(all("Missing required data file" in e for e in errors))

    def test_malformed_tsv_header_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_data = Path(tmp)
            (tmp_data / "characters.tsv").write_text("bad\theader\n", encoding="utf-8")
            (tmp_data / "phrases.tsv").write_text("\t".join(PHRASE_COLUMNS) + "\n", encoding="utf-8")
            errors, _ = validate_dataset(tmp_data, CONFIG_DIR)
            self.assertEqual(len(errors), 1)
            self.assertIn("header mismatch", errors[0])

    def test_text_and_syllable_length_rules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_data = Path(tmp)
            _write_minimal_dataset(
                tmp_data,
                chars=[
                    LexiconEntry("", "a1", "all"),
                    LexiconEntry(" 潮", "die5", "all"),
                    LexiconEntry("食飯", "ziah8 bung7", "all"),  # multi-char in characters.tsv
                    LexiconEntry("潮", "die5 ziu1", "all"),     # 2 syllables for 1 char
                ],
                phrases=[
                    LexiconEntry("潮", "die5", "all"),          # single char in phrases.tsv
                    LexiconEntry("食飯", "ziah8", "all"),       # 2 chars, 1 syllable, no 'F'
                ],
            )
            errors, _ = validate_dataset(tmp_data, CONFIG_DIR, check_order=False)
            self.assertTrue(any("invalid text" in e for e in errors))
            self.assertTrue(any("must be a single character" in e for e in errors))
            self.assertTrue(any("must have 1 syllable" in e for e in errors))
            self.assertTrue(any("must be >= 2 characters" in e for e in errors))
            self.assertTrue(any("tag with layer 'F'" in e for e in errors))

    def test_contraction_layer_f_and_ext_b_characters_allowed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_data = Path(tmp)
            _write_minimal_dataset(
                tmp_data,
                chars=[
                    LexiconEntry("勿", "mai3", "all", layer="C"),
                    LexiconEntry("愛", "ain3", "all", layer="C"),
                    LexiconEntry("𨑨", "tik4", "all", layer="C,B"),
                ],
                phrases=[
                    LexiconEntry("勿愛", "mai3", "all", layer="C,F", source="community"),
                ],
            )
            errors, warnings = validate_dataset(tmp_data, CONFIG_DIR)
            self.assertEqual(errors, [])
            self.assertEqual(warnings, [])

    def test_weight_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_data = Path(tmp)
            _write_minimal_dataset(
                tmp_data,
                chars=[
                    LexiconEntry("一", "zek8", "all", weight="0"),
                    LexiconEntry("三", "san1", "all", weight="200"),
                    LexiconEntry("二", "no6", "all", weight="50%"),
                    LexiconEntry("四", "si3", "all", weight=""),
                ],
            )
            errors, _ = validate_dataset(tmp_data, CONFIG_DIR)
            self.assertEqual(errors, [])

            for bad_weight in ("-10", "0%", "05", "abc", "50%%", "12.5"):
                with self.subTest(weight=bad_weight):
                    _write_minimal_dataset(
                        tmp_data,
                        chars=[LexiconEntry("一", "zek8", "all", weight=bad_weight)],
                    )
                    errs, _ = validate_dataset(tmp_data, CONFIG_DIR)
                    self.assertTrue(any("invalid weight" in e for e in errs))

    def test_overlapping_accent_duplicate_caught_while_disjoint_accents_allowed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_data = Path(tmp)
            # Disjoint accents with different readings for same char -> valid
            _write_minimal_dataset(
                tmp_data,
                chars=[
                    LexiconEntry("潮", "die5", "dieziu,tenghai"),
                    LexiconEntry("潮", "dio5", "suantau,riaupeng,gekion,dioion"),
                ],
            )
            errors, _ = validate_dataset(tmp_data, CONFIG_DIR)
            self.assertEqual(errors, [])

            # Overlapping accent expression -> error
            _write_minimal_dataset(
                tmp_data,
                chars=[
                    LexiconEntry("潮", "die5", "all"),
                    LexiconEntry("潮", "die5", "dieziu"),
                ],
            )
            errors, _ = validate_dataset(tmp_data, CONFIG_DIR)
            self.assertTrue(any("duplicate for accent 'dieziu'" in e for e in errors))

    def test_non_canonical_accents_layer_order_and_sort_order(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_data = Path(tmp)
            _write_minimal_dataset(
                tmp_data,
                chars=[
                    LexiconEntry("潮", "die5", "tenghai,dieziu", layer="B,C"),
                    LexiconEntry("一", "zek8", "dieziu,suantau,tenghai,riaupeng,gekion"),
                ],
            )
            errors, _ = validate_dataset(tmp_data, CONFIG_DIR)
            self.assertTrue(any("non-canonical accents 'tenghai,dieziu'" in e for e in errors))
            self.assertTrue(any("expected 'all,-dioion'" in e for e in errors))
            self.assertTrue(any("non-canonical layer order 'B,C'" in e for e in errors))

            # Unsorted rows only
            _write_minimal_dataset(
                tmp_data,
                chars=[
                    LexiconEntry("潮", "die5", "all"),
                    LexiconEntry("一", "zek8", "all"),
                ],
            )
            errs_ordered, _ = validate_dataset(tmp_data, CONFIG_DIR, check_order=True)
            self.assertTrue(any("not sorted" in e for e in errs_ordered))
            errs_unordered, _ = validate_dataset(tmp_data, CONFIG_DIR, check_order=False)
            self.assertEqual(errs_unordered, [])

    def test_phrase_missing_character_emits_warning_not_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_data = Path(tmp)
            _write_minimal_dataset(
                tmp_data,
                chars=[LexiconEntry("食", "ziah8", "all")],
                phrases=[LexiconEntry("食飯", "ziah8 bung7", "all", layer="C")],
            )
            errors, warnings = validate_dataset(tmp_data, CONFIG_DIR)
            self.assertEqual(errors, [])
            self.assertEqual(len(warnings), 1)
            self.assertIn("not in characters.tsv", warnings[0])

    def test_invalid_config_short_circuits_and_invalid_layer_or_accent_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad_cfg = Path(tmp) / "cfg"
            bad_cfg.mkdir()
            (bad_cfg / "accents.json").write_text(json.dumps({"accents": []}), encoding="utf-8")
            shutil.copy(CONFIG_DIR / "frontends.json", bad_cfg / "frontends.json")
            errors, _ = validate_dataset(DATA_DIR, bad_cfg)
            self.assertTrue(any("accents list is empty" in e for e in errors))

            tmp_data = Path(tmp) / "data"
            _write_minimal_dataset(
                tmp_data,
                chars=[
                    LexiconEntry("潮", "die5", "not_an_accent", layer="Z"),
                ],
            )
            errors, _ = validate_dataset(tmp_data, CONFIG_DIR)
            self.assertTrue(any("unknown layer tag" in e for e in errors))
            self.assertTrue(any("unknown accent" in e for e in errors))


class AutoFixAndCliTests(unittest.TestCase):
    def test_normalize_entry(self) -> None:
        accents = canonical_accent_ids(CONFIG_DIR)
        raw = LexiconEntry(
            text=" 潮 ",
            pengim=" die5 ",
            accents="tenghai,dieziu",
            layer="B,C",
            weight=" 200 ",
            source=" community ",
            note=" note ",
        )
        norm = normalize_entry(raw, accents)
        self.assertEqual(norm.text, "潮")
        self.assertEqual(norm.pengim, "die5")
        self.assertEqual(norm.accents, "dieziu,tenghai")
        self.assertEqual(norm.layer, "C,B")
        self.assertEqual(norm.weight, "200")
        self.assertEqual(norm.source, "community")
        self.assertEqual(norm.note, "note")

    def test_fix_mode_repairs_crlf_order_accents_and_layers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_data = Path(tmp)
            # Write messy CRLF file without trailing newline, unsorted, non-canonical accents & layers
            (tmp_data / "characters.tsv").write_bytes(
                (
                    "\t".join(CHAR_COLUMNS)
                    + "\r\n"
                    + "潮\tdie5\ttenghai,dieziu\tB,C\t\tcommunity\t\r\n"
                    + "一\tzek8\tdieziu,suantau,tenghai,riaupeng,gekion\t\t\tdieghv\t"
                ).encode("utf-8")
            )
            (tmp_data / "phrases.tsv").write_bytes(("\t".join(PHRASE_COLUMNS) + "\r\n").encode("utf-8"))

            errors, _ = validate_dataset(tmp_data, CONFIG_DIR, fix=True)
            self.assertEqual(errors, [])

            # Strict re-validation must now pass cleanly
            errors_after, warnings_after = validate_dataset(tmp_data, CONFIG_DIR, fix=False)
            self.assertEqual(errors_after, [])
            self.assertEqual(warnings_after, [])

            loaded = load_tsv(tmp_data / "characters.tsv", CHAR_COLUMNS)
            self.assertEqual([(e.text, e.accents, e.layer) for e in loaded], [
                ("一", "all,-dioion", ""),
                ("潮", "dieziu,tenghai", "C,B"),
            ])

    def test_fix_mode_does_not_overwrite_when_hard_errors_exist(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_data = Path(tmp)
            original = "\t".join(CHAR_COLUMNS) + "\n食\tziah7\tall\t\t\t\t\n"
            char_path = tmp_data / "characters.tsv"
            char_path.write_text(original, encoding="utf-8")
            (tmp_data / "phrases.tsv").write_text("\t".join(PHRASE_COLUMNS) + "\n", encoding="utf-8")

            errors, _ = validate_dataset(tmp_data, CONFIG_DIR, fix=True)
            self.assertTrue(errors)
            self.assertEqual(char_path.read_text(encoding="utf-8"), original)

    def test_cli_exit_codes_and_warnings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_data = Path(tmp)
            _write_minimal_dataset(
                tmp_data,
                chars=[LexiconEntry("食", "ziah8", "all")],
                phrases=[LexiconEntry("食飯", "ziah8 bung7", "all", layer="C")],
            )
            stdout, stderr = io.StringIO(), io.StringIO()
            with (
                mock.patch.object(
                    sys,
                    "argv",
                    ["validate.py", "--data-dir", str(tmp_data), "--config-dir", str(CONFIG_DIR)],
                ),
                contextlib.redirect_stdout(stdout),
                contextlib.redirect_stderr(stderr),
            ):
                rc = validate.main()
            self.assertEqual(rc, 0)
            self.assertIn("WARNING:", stdout.getvalue())
            self.assertIn("Validated cleanly (1 warning(s))", stdout.getvalue())

            # Introduce invalid checked tone -> exit code 1
            _write_minimal_dataset(
                tmp_data,
                chars=[LexiconEntry("食", "ziah7", "all")],
            )
            stdout, stderr = io.StringIO(), io.StringIO()
            with (
                mock.patch.object(
                    sys,
                    "argv",
                    ["validate.py", "--data-dir", str(tmp_data), "--config-dir", str(CONFIG_DIR)],
                ),
                contextlib.redirect_stdout(stdout),
                contextlib.redirect_stderr(stderr),
            ):
                rc = validate.main()
            self.assertEqual(rc, 1)
            self.assertIn("Validation failed", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
