#!/usr/bin/env python3
"""Validate (and optionally auto-format) pengim-ime canonical TSV and JSON files."""

from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from pathlib import Path

from common import (
    CHAR_COLUMNS,
    CONFIG_DIR,
    DATA_DIR,
    LAYER_ORDER,
    PHRASE_COLUMNS,
    WEIGHT_RE,
    LexiconEntry,
    canonical_accent_ids,
    compact_accents,
    expand_accents,
    load_accents,
    load_frontends,
    load_tsv,
    parse_layers,
    validate_pengim,
    write_tsv,
)


def normalize_entry(entry: LexiconEntry, all_accents: tuple[str, ...]) -> LexiconEntry:
    """Return a canonically normalized copy of a LexiconEntry."""
    expanded = expand_accents(entry.accents, all_accents)
    norm_accents = compact_accents(expanded, all_accents)
    layers = parse_layers(entry.layer)
    norm_layer = ",".join(tag for tag in LAYER_ORDER if tag in layers)
    return LexiconEntry(
        text=entry.text.strip(),
        pengim=" ".join(entry.pengim.strip().split()),
        accents=norm_accents,
        layer=norm_layer,
        weight=entry.weight.strip(),
        source=entry.source.strip(),
        note=entry.note.strip(),
        lineno=entry.lineno,
    )


def validate_config(config_dir: Path) -> list[str]:
    errors: list[str] = []
    accents = load_accents(config_dir)
    if not accents:
        errors.append("config/accents.json: accents list is empty")
    accent_ids = [a["id"] for a in accents]
    if len(accent_ids) != len(set(accent_ids)):
        errors.append("config/accents.json: duplicate accent ids found")

    frontends = load_frontends(config_dir)
    if not frontends:
        errors.append("config/frontends.json: frontends list is empty")
    fe_ids = [f["id"] for f in frontends]
    if len(fe_ids) != len(set(fe_ids)):
        errors.append("config/frontends.json: duplicate frontend ids found")
    suffixes = [f["suffix"] for f in frontends]
    if len(suffixes) != len(set(suffixes)):
        errors.append("config/frontends.json: duplicate frontend suffixes found")
    return errors


def validate_file_format(path: Path) -> list[str]:
    errors: list[str] = []
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        errors.append(f"{path}: file must be UTF-8 without BOM")
    if b"\r\n" in raw:
        errors.append(f"{path}: file must use LF line endings, not CRLF")
    if raw and not raw.endswith(b"\n"):
        errors.append(f"{path}: file must end with a trailing newline")
    return errors


def validate_dataset(
    data_dir: Path = DATA_DIR,
    config_dir: Path = CONFIG_DIR,
    check_order: bool = True,
    fix: bool = False,
) -> tuple[list[str], list[str]]:
    """Validate config and data TSV files. Returns (errors, warnings)."""
    errors: list[str] = []
    warnings: list[str] = []

    errors.extend(validate_config(config_dir))
    if errors:
        return errors, warnings

    all_accents = canonical_accent_ids(config_dir)
    char_path = data_dir / "characters.tsv"
    phrase_path = data_dir / "phrases.tsv"

    for path in (char_path, phrase_path):
        if not path.exists():
            errors.append(f"Missing required data file: {path}")
            continue
        if not fix:
            errors.extend(validate_file_format(path))

    if errors:
        return errors, warnings

    try:
        char_entries = load_tsv(char_path, CHAR_COLUMNS)
        phrase_entries = load_tsv(phrase_path, PHRASE_COLUMNS)
    except ValueError as exc:
        return [str(exc)], warnings

    def check_table(
        path: Path, entries: list[LexiconEntry], is_phrase: bool
    ) -> tuple[list[LexiconEntry], dict[str, set[str]]]:
        seen_triples: dict[tuple[str, str, str], int] = {}
        char_inventory: dict[str, set[str]] = defaultdict(set)
        normalized: list[LexiconEntry] = []

        for e in entries:
            loc = f"{path.name}:{e.lineno}"
            if not e.text or e.text != e.text.strip() or any(ch.isspace() for ch in e.text):
                errors.append(f"{loc}: invalid text {e.text!r}")
            elif not is_phrase and len(e.text) != 1:
                errors.append(
                    f"{loc}: characters.tsv entry must be a single character, got {e.text!r}"
                )
            elif is_phrase and len(e.text) < 2:
                errors.append(
                    f"{loc}: phrases.tsv entry must be >= 2 characters, got {e.text!r}"
                )

            pengim_errs = validate_pengim(e.pengim)
            for perr in pengim_errs:
                errors.append(f"{loc} ({e.text}): {perr}")

            layers: list[str] = []
            try:
                layers = parse_layers(e.layer)
            except ValueError as exc:
                errors.append(f"{loc} ({e.text}): {exc}")

            syls = e.pengim.split(" ") if e.pengim else []
            if not is_phrase and len(syls) != 1:
                errors.append(
                    f"{loc} ({e.text}): character entry must have 1 syllable, got {e.pengim!r}"
                )
            elif is_phrase and len(e.text) >= 2 and len(syls) != len(e.text):
                if "F" not in layers:
                    errors.append(
                        f"{loc} ({e.text}): phrase has {len(e.text)} chars but "
                        f"{len(syls)} syllables ({e.pengim!r}); tag with layer 'F' if contracted"
                    )

            expanded: list[str] = []
            try:
                expanded = expand_accents(e.accents, all_accents)
            except ValueError as exc:
                errors.append(f"{loc} ({e.text}): {exc}")

            if e.weight and not WEIGHT_RE.match(e.weight):
                errors.append(
                    f"{loc} ({e.text}): invalid weight {e.weight!r} (expected integer or N%)"
                )

            for acc in expanded:
                triple = (e.text, e.pengim, acc)
                if triple in seen_triples:
                    errors.append(
                        f"{loc} ({e.text} / {e.pengim}): duplicate for accent {acc!r} "
                        f"(already defined on line {seen_triples[triple]})"
                    )
                else:
                    seen_triples[triple] = e.lineno
                if not is_phrase:
                    char_inventory[acc].add(e.text)

            if not pengim_errs and expanded:
                norm = normalize_entry(e, all_accents)
                if not fix:
                    if norm.accents != e.accents:
                        errors.append(
                            f"{loc} ({e.text}): non-canonical accents {e.accents!r}; "
                            f"expected {norm.accents!r} (run validate.py --fix)"
                        )
                    if norm.layer != e.layer:
                        errors.append(
                            f"{loc} ({e.text}): non-canonical layer order {e.layer!r}; "
                            f"expected {norm.layer!r} (run validate.py --fix)"
                        )
                normalized.append(norm)

        if check_order and not fix and not errors:
            keys = [(e.text, e.pengim) for e in entries]
            if keys != sorted(keys):
                errors.append(
                    f"{path.name}: rows are not sorted by (text, pengim); "
                    f"run 'python3 scripts/validate.py --fix'"
                )

        return normalized, char_inventory

    norm_chars, char_inventory = check_table(char_path, char_entries, is_phrase=False)
    norm_phrases, _ = check_table(phrase_path, phrase_entries, is_phrase=True)

    # Helpful non-fatal check: warn when a phrase uses a char absent from characters.tsv
    if not errors:
        for e in phrase_entries:
            for acc in expand_accents(e.accents, all_accents):
                missing_chars = [ch for ch in e.text if ch not in char_inventory[acc]]
                if missing_chars:
                    warnings.append(
                        f"phrases.tsv:{e.lineno} ({e.text}): char(s) {''.join(missing_chars)!r} "
                        f"not in characters.tsv for accent {acc!r}"
                    )
                    break

    if fix and not errors:
        norm_chars.sort(key=lambda e: (e.text, e.pengim))
        norm_phrases.sort(key=lambda e: (e.text, e.pengim))
        write_tsv(char_path, CHAR_COLUMNS, norm_chars)
        write_tsv(phrase_path, PHRASE_COLUMNS, norm_phrases)

    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--data-dir", type=Path, default=DATA_DIR, help="Path to data directory"
    )
    parser.add_argument(
        "--config-dir", type=Path, default=CONFIG_DIR, help="Path to config directory"
    )
    parser.add_argument(
        "--no-order-check",
        action="store_true",
        help="Skip deterministic sort-order check",
    )
    parser.add_argument(
        "--fix",
        action="store_true",
        help="Auto-sort rows and normalize accent/layer formatting in place",
    )
    args = parser.parse_args()

    errors, warnings = validate_dataset(
        data_dir=args.data_dir,
        config_dir=args.config_dir,
        check_order=not args.no_order_check,
        fix=args.fix,
    )

    for w in warnings:
        print(f"WARNING: {w}")
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        print(f"\nValidation failed with {len(errors)} error(s).", file=sys.stderr)
        return 1

    action = "Formatted and validated" if args.fix else "Validated"
    print(f"{action} cleanly ({len(warnings)} warning(s)).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
