#!/usr/bin/env python3
"""Import and phonologically adapt GPL-3.0-compatible Teochew lexicons into data/*.tsv.

Supported GPL-3.0-compatible sources:
- Language-Preservation-Community/Teochew-Rime (GPL-3.0): scholarly annotated
  colloquial readings, layer tags, and Teochew phrases.
- hokkien-writing/dataset Teochew clippings (MIT): curated Teochew characters
  and colloquial phrases with Traditional Chinese glosses.
- OpenTeochew/rime-teochew (Apache-2.0, built from MIT/Public-Domain 1841-1888
  Swatow/Teochew dictionaries): missing Traditional characters and multi-source
  attested 2-4 character Teochew phrases.

All newly imported readings are adapted across all 6 canonical accents
(dieziu, suantau, tenghai, riaupeng, gekion, dioion) respecting regional
phonological invariants (ie/io, ieng/iang, iem/iam, ueng/uang, gekion ing/ik,
dioion zero-v, tenghai -m/-p merger) and never overwrite existing entries.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

from common import (
    CHAR_COLUMNS,
    CONFIG_DIR,
    DATA_DIR,
    LAYER_ORDER,
    PHRASE_COLUMNS,
    LexiconEntry,
    canonical_accent_ids,
    compact_accents,
    expand_accents,
    load_tsv,
    validate_pengim,
    validate_syllable,
    write_tsv,
)
from validate import validate_dataset

# Standard Hong Kong / Taiwan Traditional & Teochew vernacular forms that OpenCC
# STCharacters.txt maps to Kangxi orthodox variants (e.g. 床->牀, 群->羣, 脚->腳),
# which Teochew speakers commonly expect as Traditional headwords.
TRADITIONAL_WHITELIST = frozenset(
    "个丢册别凉减台床强惧戏揾桩痒禀粮脚胆猪群灶凄凑凛𠀾"
)

# LPC (Language-Preservation-Community/Teochew-Rime) layer code mapping:
#   L 文 -> L, V 白 -> C, C 合 -> F, H 訓 -> H, B 本 -> B, S 俗 -> S, T 臺 -> T, I 音/借 -> J
LPC_LAYER_MAP = {
    "L": "L",
    "V": "C",
    "C": "F",
    "H": "H",
    "B": "B",
    "S": "S",
    "T": "T",
    "I": "J",
}

_PUJ_INITIAL_MAP = (
    ("chh", "c"),
    ("ch", "z"),
    ("tsh", "c"),
    ("ts", "z"),
    ("ph", "p"),
    ("th", "t"),
    ("kh", "k"),
    ("ng", "ng"),
    ("p", "b"),
    ("t", "d"),
    ("k", "g"),
    ("b", "bh"),
    ("g", "gh"),
    ("j", "r"),
)

_INIT_SPLIT_RE = re.compile(r"^(bh|gh|ng|[bcdghklmnprstz])?(.*)$")
_PUJ_SYL_RE = re.compile(r"^([a-z]+)([1-8])$")
_LPC_TAG_RE = re.compile(r"\(([A-Z]+)\)")


def is_cjk_char(ch: str) -> bool:
    """Return True if ch is a single CJK Unified Ideograph (BMP or Extensions A-G)."""
    if len(ch) != 1:
        return False
    cp = ord(ch)
    return (
        0x3400 <= cp <= 0x4DBF
        or 0x4E00 <= cp <= 0x9FFF
        or 0xF900 <= cp <= 0xFAFF
        or 0x20000 <= cp <= 0x2FA1F
        or 0x30000 <= cp <= 0x323AF
    )


def load_pure_simplified_chars(
    st_path: Path | None, ts_path: Path | None
) -> frozenset[str]:
    """Identify PRC-Simplified-only characters from OpenCC STCharacters / TSCharacters."""
    if not st_path or not st_path.exists():
        return frozenset()
    ts_keys: set[str] = set()
    if ts_path and ts_path.exists():
        for line in ts_path.read_text(encoding="utf-8").splitlines():
            if "\t" in line:
                ts_keys.add(line.split("\t", 1)[0])

    pure_simp: set[str] = set()
    for line in st_path.read_text(encoding="utf-8").splitlines():
        if "\t" not in line:
            continue
        simp, trads_str = line.split("\t", 1)
        if len(simp) != 1 or simp in TRADITIONAL_WHITELIST:
            continue
        trads = trads_str.split(" ")
        if simp not in trads and simp not in ts_keys:
            pure_simp.add(simp)
    return frozenset(pure_simp)


def is_traditional_cjk_text(text: str, pure_simplified: frozenset[str]) -> bool:
    """Return True if every char in text is CJK and not a PRC-Simplified-only char."""
    if not text:
        return False
    return all(is_cjk_char(ch) and ch not in pure_simplified for ch in text)


def puj_to_dieghv_syllable(syl: str) -> str | None:
    """Convert an ASCII PUJ/latn_norm syllable (e.g. 'chiah8', 'tiann7', 'sur3') to canonical dieghv Peng'im."""
    s = syl.strip().lower()
    m = _PUJ_SYL_RE.match(s)
    if not m:
        return None
    body, tone = m.group(1), m.group(2)

    nasal = False
    glottal = False
    if body.endswith(("nnh", "hnn")):
        nasal = True
        glottal = True
        body = body[:-3]
    elif body.endswith("nn"):
        nasal = True
        body = body[:-2]
    elif body.endswith("h"):
        glottal = True
        body = body[:-1]

    for src, dst in _PUJ_INITIAL_MAP:
        if body.startswith(src):
            body = dst + body[len(src) :]
            break

    init_m = _INIT_SPLIT_RE.match(body)
    if not init_m:
        return None
    init, rhyme = init_m.group(1) or "", init_m.group(2)

    # Vowel & historic alveolar coda normalization (PUJ -> modern dieghv Peng'im)
    rhyme = rhyme.replace("ur", "v")
    if rhyme.endswith("t"):
        rhyme = rhyme[:-1] + "k"
    elif rhyme.endswith("n") and not rhyme.endswith("ng"):
        rhyme = rhyme[:-1] + "ng"

    if nasal:
        rhyme += "n"
    if glottal:
        rhyme += "h"

    out = f"{init}{rhyme}{tone}"
    return out if validate_syllable(out) is None else None


def puj_to_dieghv(puj_str: str) -> str | None:
    """Convert a space- or hyphen-separated PUJ/latn_norm string to canonical dieghv Peng'im."""
    tokens = [tok for tok in re.split(r"[\s-]+", puj_str.strip()) if tok]
    if not tokens:
        return None
    converted: list[str] = []
    for tok in tokens:
        c = puj_to_dieghv_syllable(tok)
        if c is None:
            return None
        converted.append(c)
    return " ".join(converted)


def adapt_syllable_for_accent(syl: str, accent: str) -> str:
    """Adapt a canonical dieghv syllable to a specific accent's phonological invariants."""
    out = syl

    # 1. ie/ien/ieh (dieziu, tenghai) vs io/ion/ioh (suantau, riaupeng, gekion, dioion)
    if accent in ("dieziu", "tenghai"):
        out = re.sub(r"io(n?h?[1-8])$", r"ie\1", out)
    else:
        out = re.sub(r"ie(n?h?[1-8])$", r"io\1", out)

    # 2. dieziu ieng/iek/iem/iep vs other 5 accents iang/iak/iam/iap
    if accent == "dieziu":
        out = re.sub(r"ia([mp])([1-8])$", r"ie\1\2", out)
    else:
        out = re.sub(r"ie(ng|k|m|p)([1-8])$", r"ia\1\2", out)

    # 3. ueng/uek -> uang/uak for suantau, tenghai, riaupeng
    if accent in ("suantau", "tenghai", "riaupeng"):
        out = re.sub(r"ue(ng|k)([1-8])$", r"ua\1\2", out)

    # 4. gekion (Kityang): -ing/-ik -> -eng/-ek
    if accent == "gekion":
        out = re.sub(r"i(ng|k)([1-8])$", r"e\1\2", out)

    # 5. dioion (Teoyeo): zero 'v' vowel (vng -> ng when valid, else ung; v -> u)
    if accent == "dioion" and "v" in out:
        cand = re.sub(r"vng([1-8])$", r"ng\1", out)
        if cand != out and validate_syllable(cand) is None:
            out = cand
        if "v" in out:
            out = out.replace("v", "u")

    # 6. tenghai (Tenghai): merge post-vocalic -m/-p -> -ng/-k (keep syllabic m/mh)
    if accent == "tenghai":
        out = re.sub(r"([aeiouv])m([1-8])$", r"\1ng\2", out)
        out = re.sub(r"([aeiouv])p([48])$", r"\1k\2", out)

    return out if validate_syllable(out) is None else syl


def adapt_pengim_for_accent(pengim: str, accent: str) -> str:
    """Adapt a space-separated canonical Peng'im string for a target accent."""
    return " ".join(adapt_syllable_for_accent(s, accent) for s in pengim.split(" "))


def _normalize_layer_tags(tags: set[str]) -> str:
    return ",".join(t for t in LAYER_ORDER if t in tags)


def parse_lpc_dict(
    path: Path, pure_simplified: frozenset[str] = frozenset()
) -> tuple[list[tuple[str, str, str, str]], list[tuple[str, str, str, str]]]:
    """Parse Language-Preservation-Community/Teochew-Rime teochew.dict.yaml (GPL-3.0).

    Returns (char_candidates, phrase_candidates), each item as
    (text, pengim, layer, note).
    """
    chars: list[tuple[str, str, str, str]] = []
    phrases: list[tuple[str, str, str, str]] = []
    in_body = False

    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line == "...":
            in_body = True
            continue
        if not in_body or not line or line.startswith("#"):
            continue

        note = ""
        if "#" in line:
            line, comment = line.split("#", 1)
            note = comment.strip()
        parts = line.rstrip().split("\t")
        if len(parts) < 2:
            continue
        text = parts[0].strip()
        code_raw = " ".join(parts[1].strip().split())
        if not is_traditional_cjk_text(text, pure_simplified):
            continue

        # Extract and normalize LPC layer tags like '(V)', '(TC)', '(I)'
        lpc_tags: set[str] = set()
        for m in _LPC_TAG_RE.finditer(code_raw):
            for ch in m.group(1):
                if ch in LPC_LAYER_MAP:
                    lpc_tags.add(LPC_LAYER_MAP[ch])
        clean_code = _LPC_TAG_RE.sub("", code_raw)
        clean_code = " ".join(clean_code.split())

        # Normalize minor non-canonical spellings in LPC (ao -> au, ug -> uk)
        norm_syls = []
        for s in clean_code.split(" "):
            s = s.replace("ao", "au")
            s = re.sub(r"g([48])$", r"k\1", s)
            norm_syls.append(s)
        clean_code = " ".join(norm_syls)

        if validate_pengim(clean_code):
            continue
        syls = clean_code.split(" ")
        layer = _normalize_layer_tags(lpc_tags)

        if len(text) == 1 and len(syls) == 1:
            chars.append((text, clean_code, layer, note))
        elif len(text) >= 2 and (len(syls) == len(text) or "F" in lpc_tags):
            phrases.append((text, clean_code, layer, note))

    return chars, phrases


def parse_hokkien_clippings(
    clippings_dir: Path, pure_simplified: frozenset[str] = frozenset()
) -> tuple[list[tuple[str, str, str]], list[tuple[str, str, str]]]:
    """Parse MIT-licensed hokkien-writing/dataset Teochew clippings CSVs.

    Returns (char_candidates, phrase_candidates) as (text, pengim, note).
    """
    chars: list[tuple[str, str, str]] = []
    phrases: list[tuple[str, str, str]] = []

    for fname in ("teochew.csv", "teochew.khau_sek.csv", "teochew.chars.csv"):
        path = clippings_dir / fname
        if not path.exists():
            continue
        with path.open(encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                latn_raw = (row.get("latn_norm") or "").strip()
                han_raw = (row.get("han") or "").strip()
                zh_tw = (row.get("zh_TW") or "").strip().replace("|", "／")
                if not latn_raw or not han_raw:
                    continue

                for latn_opt in latn_raw.split("|"):
                    pengim = puj_to_dieghv(latn_opt)
                    if not pengim:
                        continue
                    syls = pengim.split(" ")
                    for han_opt in han_raw.split("|"):
                        text = han_opt.strip()
                        if not is_traditional_cjk_text(text, pure_simplified):
                            continue
                        if len(text) == 1 and len(syls) == 1:
                            chars.append((text, pengim, zh_tw))
                        elif 2 <= len(text) <= 4 and len(syls) == len(text):
                            phrases.append((text, pengim, zh_tw))

    return chars, phrases


def parse_openteochew_dicts(
    ot_dir: Path,
    pure_simplified: frozenset[str] = frozenset(),
    min_phrase_weight: int = 102,
    max_phrase_len: int = 4,
) -> tuple[list[tuple[str, str, int]], list[tuple[str, str, int]]]:
    """Parse Apache-2.0 OpenTeochew/rime-teochew teochew_chars & teochew dicts.

    Returns (char_candidates, phrase_candidates) as (text, pengim, source_weight).
    """
    chars: list[tuple[str, str, int]] = []
    phrases: list[tuple[str, str, int]] = []

    def iter_rime_rows(path: Path):
        in_body = False
        for raw in path.read_text(encoding="utf-8").splitlines():
            if raw == "...":
                in_body = True
                continue
            if not in_body or not raw.strip() or raw.startswith("#"):
                continue
            parts = raw.split("\t")
            if len(parts) < 2:
                continue
            text = parts[0].strip()
            code = " ".join(parts[1].strip().split())
            w = int(parts[2].strip()) if len(parts) > 2 and parts[2].strip().isdigit() else 0
            yield text, code, w

    chars_path = ot_dir / "teochew_chars.dict.yaml"
    if chars_path.exists():
        for text, code, w in iter_rime_rows(chars_path):
            if len(text) != 1 or not is_traditional_cjk_text(text, pure_simplified):
                continue
            pengim = puj_to_dieghv_syllable(code)
            if pengim:
                chars.append((text, pengim, w))

    words_path = ot_dir / "teochew.dict.yaml"
    if words_path.exists():
        for text, code, w in iter_rime_rows(words_path):
            if w < min_phrase_weight:
                continue
            if not (2 <= len(text) <= max_phrase_len):
                continue
            if not is_traditional_cjk_text(text, pure_simplified):
                continue
            pengim = puj_to_dieghv(code)
            if not pengim or len(pengim.split(" ")) != len(text):
                continue
            phrases.append((text, pengim, w))

    return chars, phrases


def merge_sources(
    data_dir: Path = DATA_DIR,
    config_dir: Path = CONFIG_DIR,
    lpc_dict: Path | None = None,
    clippings_dir: Path | None = None,
    openteochew_dir: Path | None = None,
    st_chars_path: Path | None = None,
    ts_chars_path: Path | None = None,
    min_phrase_weight: int = 102,
    dry_run: bool = False,
) -> dict[str, int]:
    """Merge selected open-source lexicons into data/*.tsv cleanly without overwriting existing rows."""
    accents = canonical_accent_ids(config_dir)
    pure_simp = load_pure_simplified_chars(st_chars_path, ts_chars_path)

    existing_chars = load_tsv(data_dir / "characters.tsv", CHAR_COLUMNS)
    existing_phrases = load_tsv(data_dir / "phrases.tsv", PHRASE_COLUMNS)

    existing_char_set = {e.text for e in existing_chars}
    existing_phrase_set = {e.text for e in existing_phrases}
    existing_char_by_pair: dict[tuple[str, str], int] = {}
    existing_char_triples: set[tuple[str, str, str]] = set()
    existing_phrase_triples: set[tuple[str, str, str]] = set()
    orig_char_inventory_by_accent: dict[str, set[str]] = defaultdict(set)
    char_inventory_by_accent: dict[str, set[str]] = defaultdict(set)

    # Keep mutable copy of existing_chars so missing-accent gaps can merge cleanly into the same row
    merged_existing_chars = list(existing_chars)
    for idx, e in enumerate(merged_existing_chars):
        existing_char_by_pair[(e.text, e.pengim)] = idx
        for acc in expand_accents(e.accents, accents):
            existing_char_triples.add((e.text, e.pengim, acc))
            orig_char_inventory_by_accent[acc].add(e.text)
            char_inventory_by_accent[acc].add(e.text)
    for e in existing_phrases:
        for acc in expand_accents(e.accents, accents):
            existing_phrase_triples.add((e.text, e.pengim, acc))

    # Pending additions indexed by (text, adapted_pengim) -> meta
    new_char_accents: dict[tuple[str, str], dict] = {}
    new_phrase_accents: dict[tuple[str, str], dict] = {}

    def register_char(
        text: str,
        base_pengim: str,
        layer: str,
        source: str,
        note: str,
        only_if_missing_char: bool,
    ) -> None:
        if only_if_missing_char and text in existing_char_set:
            return
        for acc in accents:
            adapted = adapt_pengim_for_accent(base_pengim, acc)
            if (text, adapted, acc) in existing_char_triples:
                continue
            key = (text, adapted)
            if key in existing_char_by_pair:
                # Only extend an existing (text, pengim) row to accents that completely lack `text`,
                # or when an explicit scholarly layer tag (e.g. LPC literary 'L') is provided.
                if text in orig_char_inventory_by_accent[acc] and not layer:
                    continue
                idx = existing_char_by_pair[key]
                old = merged_existing_chars[idx]
                combined_acc = set(expand_accents(old.accents, accents)) | {acc}
                merged_existing_chars[idx] = LexiconEntry(
                    text=old.text,
                    pengim=old.pengim,
                    accents=compact_accents(combined_acc, accents),
                    layer=old.layer or layer,
                    weight=old.weight,
                    source=old.source,
                    note=old.note or note,
                )
                existing_char_triples.add((text, adapted, acc))
                char_inventory_by_accent[acc].add(text)
                continue
            if key not in new_char_accents:
                new_char_accents[key] = {
                    "accents": set(),
                    "layer": layer,
                    "source": source,
                    "note": note,
                }
            meta = new_char_accents[key]
            meta["accents"].add(acc)
            if layer and not meta["layer"]:
                meta["layer"] = layer
            if note and not meta["note"]:
                meta["note"] = note
            char_inventory_by_accent[acc].add(text)

    def register_phrase(
        text: str,
        base_pengim: str,
        layer: str,
        weight: str,
        source: str,
        note: str,
    ) -> None:
        # Preserve existing carefully curated 6-accent phrase entries without cross-accent pollution
        if text in existing_phrase_set:
            return
        for acc in accents:
            # Ensure every char in the phrase exists in characters.tsv for this accent (0 warnings!)
            if any(ch not in char_inventory_by_accent[acc] for ch in text):
                continue
            adapted = adapt_pengim_for_accent(base_pengim, acc)
            if (text, adapted, acc) in existing_phrase_triples:
                continue
            key = (text, adapted)
            if key not in new_phrase_accents:
                new_phrase_accents[key] = {
                    "accents": set(),
                    "layer": layer,
                    "weight": weight,
                    "source": source,
                    "note": note,
                }
            meta = new_phrase_accents[key]
            meta["accents"].add(acc)
            if layer and not meta["layer"]:
                meta["layer"] = layer
            if note and not meta["note"]:
                meta["note"] = note
            # Keep higher numeric weight if multiple sources agree
            if weight.isdigit() and (not meta["weight"].isdigit() or int(weight) > int(meta["weight"])):
                meta["weight"] = weight

    # 1. Characters first (so phrase char-inventory checks include newly imported chars)
    lpc_phrases: list[tuple[str, str, str, str]] = []
    if lpc_dict and lpc_dict.exists():
        lpc_chars, lpc_phrases = parse_lpc_dict(lpc_dict, pure_simp)
        for text, pengim, layer, note in lpc_chars:
            # Import missing chars OR scholarly annotated readings from LPC (GPL-3.0)
            only_missing = not bool(layer)
            register_char(text, pengim, layer, "lpc", note, only_if_missing_char=only_missing)

    clip_phrases: list[tuple[str, str, str]] = []
    if clippings_dir and clippings_dir.exists():
        clip_chars, clip_phrases = parse_hokkien_clippings(clippings_dir, pure_simp)
        for text, pengim, note in clip_chars:
            # Curated clippings with glosses can add colloquial readings; bare char list adds missing chars
            register_char(text, pengim, "", "hokkien-writing", note, only_if_missing_char=not bool(note))

    ot_phrases: list[tuple[str, str, int]] = []
    if openteochew_dir and openteochew_dir.exists():
        ot_chars, ot_phrases = parse_openteochew_dicts(
            openteochew_dir,
            pure_simplified=pure_simp,
            min_phrase_weight=min_phrase_weight,
        )
        # Only add missing Traditional characters from OpenTeochew (avoid cross-accent pollution on existing chars)
        for text, pengim, _w in ot_chars:
            register_char(text, pengim, "", "openteochew", "", only_if_missing_char=True)

    # 2. Phrases (prioritize curated LPC -> hokkien-writing clippings -> attested OpenTeochew)
    for text, pengim, layer, note in lpc_phrases:
        register_phrase(text, pengim, layer, "200", "lpc", note)

    for text, pengim, note in clip_phrases:
        register_phrase(text, pengim, "C", "200", "hokkien-writing", note)

    # Sort OpenTeochew phrases by weight descending so highest-confidence readings win
    for text, pengim, src_w in sorted(ot_phrases, key=lambda x: (-x[2], x[0], x[1])):
        rime_w = "150" if src_w >= 105 else "100"
        register_phrase(text, pengim, "", rime_w, "openteochew", "")

    added_chars = [
        LexiconEntry(
            text=text,
            pengim=pengim,
            accents=compact_accents(meta["accents"], accents),
            layer=meta["layer"],
            weight="",
            source=meta["source"],
            note=meta["note"],
        )
        for (text, pengim), meta in sorted(new_char_accents.items())
    ]
    added_phrases = [
        LexiconEntry(
            text=text,
            pengim=pengim,
            accents=compact_accents(meta["accents"], accents),
            layer=meta["layer"],
            weight=meta["weight"],
            source=meta["source"],
            note=meta["note"],
        )
        for (text, pengim), meta in sorted(new_phrase_accents.items())
    ]

    all_chars = sorted([*merged_existing_chars, *added_chars], key=lambda e: (e.text, e.pengim))
    all_phrases = sorted([*existing_phrases, *added_phrases], key=lambda e: (e.text, e.pengim))

    new_unique_chars = len({e.text for e in all_chars} - existing_char_set)
    new_unique_phrases = len({e.text for e in all_phrases} - existing_phrase_set)

    if not dry_run:
        write_tsv(data_dir / "characters.tsv", CHAR_COLUMNS, all_chars)
        write_tsv(data_dir / "phrases.tsv", PHRASE_COLUMNS, all_phrases)
        errors, warnings = validate_dataset(data_dir=data_dir, config_dir=config_dir, fix=True)
        if errors:
            raise RuntimeError(f"Imported dataset failed validation with {len(errors)} error(s): {errors[:5]}")
        if warnings:
            print(f"Note: {len(warnings)} validation warning(s) after import.", file=sys.stderr)

    return {
        "added_char_rows": len(added_chars),
        "added_unique_chars": new_unique_chars,
        "total_unique_chars": len({e.text for e in all_chars}),
        "added_phrase_rows": len(added_phrases),
        "added_unique_phrases": new_unique_phrases,
        "total_unique_phrases": len({e.text for e in all_phrases}),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--config-dir", type=Path, default=CONFIG_DIR)
    parser.add_argument("--lpc-dict", type=Path, default=None, help="Path to LPC teochew.dict.yaml")
    parser.add_argument("--clippings-dir", type=Path, default=None, help="Path to hokkien-writing clippings dir")
    parser.add_argument("--openteochew-dir", type=Path, default=None, help="Path to OpenTeochew/rime-teochew dir")
    parser.add_argument("--st-chars", type=Path, default=None, help="Optional OpenCC STCharacters.txt for S/T filter")
    parser.add_argument("--ts-chars", type=Path, default=None, help="Optional OpenCC TSCharacters.txt for S/T filter")
    parser.add_argument("--min-phrase-weight", type=int, default=102, help="Min OpenTeochew phrase weight (default: 102)")
    parser.add_argument("--dry-run", action="store_true", help="Compute stats without modifying data/*.tsv")
    args = parser.parse_args()

    result = merge_sources(
        data_dir=args.data_dir,
        config_dir=args.config_dir,
        lpc_dict=args.lpc_dict,
        clippings_dir=args.clippings_dir,
        openteochew_dir=args.openteochew_dir,
        st_chars_path=args.st_chars,
        ts_chars_path=args.ts_chars,
        min_phrase_weight=args.min_phrase_weight,
        dry_run=args.dry_run,
    )
    prefix = "[DRY RUN] " if args.dry_run else ""
    print(
        f"{prefix}Import summary: "
        f"+{result['added_unique_chars']:,} unique chars (+{result['added_char_rows']:,} rows -> {result['total_unique_chars']:,} total); "
        f"+{result['added_unique_phrases']:,} unique phrases (+{result['added_phrase_rows']:,} rows -> {result['total_unique_phrases']:,} total)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
