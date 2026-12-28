#!/usr/bin/env python3
"""Migrate legacy kahaani/dieghv *.dict.yaml files into canonical data/*.tsv.

Preserves 100% of unique (text, pengim) pairs across all 6 accents, records
provenance ('dieghv' for base 1983 dictionary entries vs 'dieghv-ext' for
supplemental entries), deduplicates redundant rows, and verifies exact
round-trip parity against the source *.dict.yaml files.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from pathlib import Path

from common import (
    CHAR_COLUMNS,
    DATA_DIR,
    PHRASE_COLUMNS,
    REPO_ROOT,
    LexiconEntry,
    canonical_accent_ids,
    compact_accents,
    expand_accents,
    write_tsv,
)


def parse_legacy_dict(path: Path) -> list[tuple[str, str, str]]:
    """Return list of (text, pengim, source_tag) from a legacy dieghv *.dict.yaml."""
    rows: list[tuple[str, str, str]] = []
    in_body = False
    section = "dieghv"

    with path.open(encoding="utf-8") as f:
        for raw in f:
            line = raw.rstrip("\r\n")
            if line == "...":
                in_body = True
                continue
            if not in_body or not line:
                continue
            if line.startswith("#"):
                if "增補" in line:
                    section = "dieghv-ext"
                elif "字典字音" in line:
                    section = "dieghv"
                continue
            parts = line.split("\t")
            text = parts[0].strip()
            pengim = " ".join(parts[1].strip().split())
            rows.append((text, pengim, section))
    return rows


def migrate(source_dir: Path, out_dir: Path) -> tuple[int, int]:
    accents = canonical_accent_ids()

    # Map (text, pengim) -> {"accents": set[str], "sources": set[str]}
    char_records: dict[tuple[str, str], dict[str, set[str]]] = defaultdict(
        lambda: {"accents": set(), "sources": set()}
    )
    phrase_records: dict[tuple[str, str], dict[str, set[str]]] = defaultdict(
        lambda: {"accents": set(), "sources": set()}
    )
    legacy_sets: dict[str, set[tuple[str, str]]] = {}

    for accent in accents:
        dict_path = source_dir / f"{accent}.dict.yaml"
        if not dict_path.exists():
            raise FileNotFoundError(f"Missing legacy dictionary: {dict_path}")

        accent_pairs: set[tuple[str, str]] = set()
        for text, pengim, src in parse_legacy_dict(dict_path):
            key = (text, pengim)
            accent_pairs.add(key)
            target = char_records if len(text) == 1 else phrase_records
            target[key]["accents"].add(accent)
            target[key]["sources"].add(src)
        legacy_sets[accent] = accent_pairs

    def to_entries(
        records: dict[tuple[str, str], dict[str, set[str]]],
    ) -> list[LexiconEntry]:
        entries: list[LexiconEntry] = []
        for (text, pengim), meta in sorted(records.items(), key=lambda kv: kv[0]):
            # Prefer 'dieghv' if present in base dictionary in any accent
            src = "dieghv" if "dieghv" in meta["sources"] else "dieghv-ext"
            entries.append(
                LexiconEntry(
                    text=text,
                    pengim=pengim,
                    accents=compact_accents(meta["accents"], accents),
                    layer="",
                    weight="",
                    source=src,
                    note="",
                )
            )
        return entries

    char_entries = to_entries(char_records)
    phrase_entries = to_entries(phrase_records)

    # Verify exact 100% lossless round-trip parity for all 6 accents
    reconstructed: dict[str, set[tuple[str, str]]] = {a: set() for a in accents}
    for entry in (*char_entries, *phrase_entries):
        for a in expand_accents(entry.accents, accents):
            reconstructed[a].add((entry.text, entry.pengim))

    for accent in accents:
        if reconstructed[accent] != legacy_sets[accent]:
            missing = legacy_sets[accent] - reconstructed[accent]
            extra = reconstructed[accent] - legacy_sets[accent]
            raise RuntimeError(
                f"Parity mismatch for {accent}: missing={len(missing)}, extra={len(extra)}"
            )

    write_tsv(out_dir / "characters.tsv", CHAR_COLUMNS, char_entries)
    write_tsv(out_dir / "phrases.tsv", PHRASE_COLUMNS, phrase_entries)
    return len(char_entries), len(phrase_entries)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source-dir",
        type=Path,
        default=REPO_ROOT,
        help="Directory containing legacy <accent>.dict.yaml files",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DATA_DIR,
        help="Output directory for characters.tsv and phrases.tsv",
    )
    args = parser.parse_args()
    n_chars, n_phrases = migrate(args.source_dir, args.out_dir)
    print(
        f"Migrated successfully with 100% 6-accent parity: "
        f"{n_chars} character rows -> {args.out_dir / 'characters.tsv'}, "
        f"{n_phrases} phrase rows -> {args.out_dir / 'phrases.tsv'}"
    )


if __name__ == "__main__":
    main()
