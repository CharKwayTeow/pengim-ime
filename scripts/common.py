"""Shared utilities, constants, and parsers for pengim-ime."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

REPO_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = REPO_ROOT / "config"
DATA_DIR = REPO_ROOT / "data"

CHAR_COLUMNS = ("char", "pengim", "accents", "layer", "weight", "source", "note")
PHRASE_COLUMNS = ("phrase", "pengim", "accents", "layer", "weight", "source", "note")

# Layer codes (ordered canonically):
#   L = 文讀 (Literary reading)
#   C = 白讀 (Colloquial reading)
#   B = 本字 (Etymological / original character)
#   S = 俗字 (Common / vernacular character form)
#   J = 借字 (Phonetic-loan / borrowed character)
#   H = 訓讀 (Semantic reading)
#   F = 合音 (Fused syllable / contraction)
#   T = 臺語 (Taiwanese / Hokkien convention)
LAYER_LABELS = {
    "L": "文讀",
    "C": "白讀",
    "B": "本字",
    "S": "俗字",
    "J": "借字",
    "H": "訓讀",
    "F": "合音",
    "T": "臺語",
}
LAYER_ORDER = tuple(LAYER_LABELS.keys())

VALID_INITIALS = (
    "bh",
    "gh",
    "ng",
    "b",
    "c",
    "d",
    "g",
    "h",
    "k",
    "l",
    "m",
    "n",
    "p",
    "r",
    "s",
    "t",
    "z",
)

# Canonical dieghv Peng'im syllable regex:
# - Either syllabic nasal: m / mh, or optional consonant initial + ng / ngh + tone 1-8 (e.g. mng5, hng5, hngh4)
# - Or optional initial + vowel nucleus ([aeiouv]{1,3}) + optional coda (m/n/ng/p/k + optional h, or h) + tone 1-8
SYLLABIC_NASAL_RE = re.compile(r"^(?:(?:bh|gh|[bcdghklmnprstz])?ngh?|mh?)[1-8]$")
REGULAR_SYLLABLE_RE = re.compile(
    r"^(?:bh|gh|ng|[bcdghklmnprstz])?[aeiouv]{1,3}(?:(?:m|ng|n)?h?|[pk])[1-8]$"
)
WEIGHT_RE = re.compile(r"^(?:[1-9]\d*%?|0)$")


@dataclass(frozen=True)
class LexiconEntry:
    text: str
    pengim: str
    accents: str
    layer: str = ""
    weight: str = ""
    source: str = ""
    note: str = ""
    lineno: int = 0


def load_accents(config_dir: Path = CONFIG_DIR) -> list[dict]:
    with (config_dir / "accents.json").open(encoding="utf-8") as f:
        return json.load(f)["accents"]


def load_frontends(config_dir: Path = CONFIG_DIR) -> list[dict]:
    with (config_dir / "frontends.json").open(encoding="utf-8") as f:
        return json.load(f)["frontends"]


def canonical_accent_ids(config_dir: Path = CONFIG_DIR) -> tuple[str, ...]:
    return tuple(a["id"] for a in load_accents(config_dir))


def expand_accents(expr: str, all_accents: Iterable[str]) -> list[str]:
    """Expand an accent expression like 'all', 'dieziu,tenghai', or 'all,-dioion'.

    Returns accent IDs in canonical order. Raises ValueError on invalid syntax.
    """
    ordered = list(all_accents)
    valid_set = set(ordered)

    if not expr or not expr.strip():
        raise ValueError("accents field cannot be empty")
    if any(ch.isspace() for ch in expr):
        raise ValueError(f"accents field must not contain whitespace: {expr!r}")

    tokens = expr.split(",")
    selected: set[str] = set()
    seen_tokens: set[str] = set()

    if tokens[0] == "all":
        selected = set(ordered)
        for tok in tokens[1:]:
            if not tok.startswith("-"):
                raise ValueError(
                    f"after 'all', only exclusions ('-accent') are allowed: {expr!r}"
                )
            acc = tok[1:]
            if acc not in valid_set:
                raise ValueError(f"unknown accent {acc!r} in {expr!r}")
            if acc in seen_tokens:
                raise ValueError(f"duplicate exclusion {tok!r} in {expr!r}")
            seen_tokens.add(acc)
            selected.discard(acc)
    else:
        for tok in tokens:
            if tok == "all" or tok.startswith("-"):
                raise ValueError(
                    f"'all' and '-accent' exclusions must start with 'all': {expr!r}"
                )
            if tok not in valid_set:
                raise ValueError(f"unknown accent {tok!r} in {expr!r}")
            if tok in seen_tokens:
                raise ValueError(f"duplicate accent {tok!r} in {expr!r}")
            seen_tokens.add(tok)
            selected.add(tok)

    if not selected:
        raise ValueError(f"accent expression resolves to empty set: {expr!r}")

    return [a for a in ordered if a in selected]


def compact_accents(accent_set: Iterable[str], all_accents: Iterable[str]) -> str:
    """Format a non-empty set of accents into the canonical compact expression."""
    ordered = list(all_accents)
    selected = set(accent_set)
    if not selected:
        raise ValueError("cannot compact empty accent set")
    if not selected.issubset(set(ordered)):
        unknown = sorted(selected - set(ordered))
        raise ValueError(f"unknown accents: {unknown}")

    if len(selected) == len(ordered):
        return "all"
    missing = [a for a in ordered if a not in selected]
    if len(missing) == 1 and len(ordered) >= 4:
        return f"all,-{missing[0]}"
    return ",".join(a for a in ordered if a in selected)


def validate_syllable(syl: str) -> str | None:
    """Return an error string if a canonical Peng'im syllable is invalid, else None."""
    if not syl:
        return "empty syllable"
    if not (SYLLABIC_NASAL_RE.match(syl) or REGULAR_SYLLABLE_RE.match(syl)):
        return f"invalid Peng'im syllable syntax: {syl!r}"

    body, tone = syl[:-1], syl[-1]
    is_checked_coda = body.endswith(("p", "k", "h"))
    is_checked_tone = tone in ("4", "8")
    if is_checked_coda and not is_checked_tone:
        return f"checked coda (-p/-k/-h) must have tone 4 or 8: {syl!r}"
    if is_checked_tone and not is_checked_coda:
        return f"checked tone (4 or 8) must end in -p, -k, or -h: {syl!r}"
    return None


def validate_pengim(pengim: str) -> list[str]:
    """Validate a space-separated canonical Peng'im string."""
    errors: list[str] = []
    if not pengim:
        return ["pengim cannot be empty"]
    if pengim != pengim.strip() or "  " in pengim or "\t" in pengim:
        errors.append(f"pengim has leading/trailing/extra whitespace: {pengim!r}")
    for syl in pengim.split(" "):
        err = validate_syllable(syl)
        if err:
            errors.append(err)
    return errors


def parse_layers(layer_str: str) -> list[str]:
    """Parse and validate a comma-separated layer string (empty allowed)."""
    if not layer_str:
        return []
    if any(ch.isspace() for ch in layer_str):
        raise ValueError(f"layer must not contain whitespace: {layer_str!r}")
    tags = layer_str.split(",")
    seen: set[str] = set()
    for tag in tags:
        if tag not in LAYER_LABELS:
            raise ValueError(
                f"unknown layer tag {tag!r} (valid: {', '.join(LAYER_ORDER)})"
            )
        if tag in seen:
            raise ValueError(f"duplicate layer tag {tag!r} in {layer_str!r}")
        seen.add(tag)
    return tags


def load_tsv(path: Path, expected_columns: tuple[str, ...]) -> list[LexiconEntry]:
    """Load a canonical TSV file strictly checking column count and headers."""
    entries: list[LexiconEntry] = []
    with path.open(encoding="utf-8", newline="") as f:
        header_line = f.readline()
        if not header_line:
            raise ValueError(f"{path}: file is empty")
        header = tuple(header_line.rstrip("\r\n").split("\t"))
        if header != expected_columns:
            raise ValueError(
                f"{path}: header mismatch; expected {expected_columns}, got {header}"
            )
        for lineno, raw in enumerate(f, start=2):
            line = raw.rstrip("\r\n")
            if not line:
                continue
            parts = line.split("\t")
            if len(parts) != len(expected_columns):
                raise ValueError(
                    f"{path}:{lineno}: expected {len(expected_columns)} columns, got {len(parts)}"
                )
            entries.append(
                LexiconEntry(
                    text=parts[0],
                    pengim=parts[1],
                    accents=parts[2],
                    layer=parts[3],
                    weight=parts[4],
                    source=parts[5],
                    note=parts[6],
                    lineno=lineno,
                )
            )
    return entries


def write_tsv(
    path: Path, columns: tuple[str, ...], entries: Iterable[LexiconEntry]
) -> None:
    """Write entries to a canonical UTF-8 (LF) TSV file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        f.write("\t".join(columns) + "\n")
        for e in entries:
            row = (e.text, e.pengim, e.accents, e.layer, e.weight, e.source, e.note)
            if any("\t" in col or "\n" in col or "\r" in col for col in row):
                raise ValueError(f"invalid control character in row: {row!r}")
            f.write("\t".join(row) + "\n")
