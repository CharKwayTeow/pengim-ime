#!/usr/bin/env python3
"""CLI lookup, 4-frontend preview, accent comparison, and semantic diff tool for pengim-ime."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

from build import adapt_rule_for_tones, format_dict_code
from common import (
    CHAR_COLUMNS,
    CONFIG_DIR,
    DATA_DIR,
    LAYER_LABELS,
    PHRASE_COLUMNS,
    REPO_ROOT,
    LexiconEntry,
    canonical_accent_ids,
    expand_accents,
    load_accents,
    load_frontends,
    load_tsv,
    parse_layers,
    validate_pengim,
)
from import_lexicon import adapt_pengim_for_accent


def apply_rime_rules(text: str, rules: list[str]) -> str:
    """Apply Rime xform/xlit rules (as defined in config/frontends.json) to a string."""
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


def preview_reading(
    pengim: str,
    layer: str = "",
    config_dir: Path = CONFIG_DIR,
) -> list[dict[str, str]]:
    """Render a canonical Peng'im string across all 4 frontends (typing keys & candidate comment)."""
    errs = validate_pengim(pengim)
    if errs:
        raise ValueError("; ".join(errs))
    layers = parse_layers(layer)
    code_with_layer = format_dict_code(LexiconEntry("字", pengim, "all", layer=",".join(layers)))
    frontends = load_frontends(config_dir)

    previews: list[dict[str, str]] = []
    syls_with_tone = pengim.split(" ")
    syls_toneless = [re.sub(r"[1-8]", "", s) for s in syls_with_tone]

    for fe in frontends:
        xform_rules = fe["transform_algebra"]
        tone_rules = [adapt_rule_for_tones(r) for r in xform_rules]
        key_toneless = " ".join(apply_rime_rules(s, xform_rules) for s in syls_toneless)
        key_with_tone = " ".join(apply_rime_rules(s, tone_rules) for s in syls_with_tone)
        comment = apply_rime_rules(code_with_layer, fe["comment_format"])
        previews.append(
            {
                "id": fe["id"],
                "zh_name": fe["zh_name"],
                "en_name": fe["en_name"],
                "toneless_key": key_toneless,
                "tone_key": key_with_tone,
                "comment": comment,
            }
        )
    return previews


def _matches_pengim_query(entry_pengim: str, query: str) -> bool:
    q = query.strip().lower()
    if not q:
        return False
    if entry_pengim == q:
        return True
    has_digits = any(ch.isdigit() for ch in q)
    q_syls = q.split()
    e_syls = entry_pengim.split(" ")
    e_toneless = [re.sub(r"[1-8]", "", s) for s in e_syls]

    if len(q_syls) == 1:
        tok = q_syls[0]
        return tok in (e_syls if has_digits else e_toneless)
    if has_digits:
        return entry_pengim == " ".join(q_syls)
    return e_toneless == q_syls


def search_entries(
    query: str,
    data_dir: Path = DATA_DIR,
    config_dir: Path = CONFIG_DIR,
    accent: str | None = None,
    entry_type: str = "all",
    source: str | None = None,
    layer: str | None = None,
    exact: bool = False,
) -> list[dict]:
    """Search characters.tsv and/or phrases.tsv by headword or Peng'im reading."""
    accent_ids = canonical_accent_ids(config_dir)
    if accent and accent not in accent_ids:
        raise ValueError(f"Unknown accent {accent!r} (valid: {', '.join(accent_ids)})")
    if layer and layer not in LAYER_LABELS:
        raise ValueError(f"Unknown layer {layer!r} (valid: {', '.join(LAYER_LABELS)})")

    tables: list[tuple[str, list[LexiconEntry]]] = []
    if entry_type in ("all", "char"):
        tables.append(("char", load_tsv(data_dir / "characters.tsv", CHAR_COLUMNS)))
    if entry_type in ("all", "phrase"):
        tables.append(("phrase", load_tsv(data_dir / "phrases.tsv", PHRASE_COLUMNS)))

    q = query.strip()
    is_ascii = q.isascii()
    results: list[dict] = []

    for kind, entries in tables:
        for e in entries:
            if source and e.source != source:
                continue
            if layer and layer not in parse_layers(e.layer):
                continue
            if accent and accent not in expand_accents(e.accents, accent_ids):
                continue

            if is_ascii:
                matched = _matches_pengim_query(e.pengim, q)
            else:
                matched = (e.text == q) if exact else (q in e.text)
            if not matched:
                continue

            results.append(
                {
                    "type": kind,
                    "text": e.text,
                    "pengim": e.pengim,
                    "accents": e.accents,
                    "layer": e.layer,
                    "weight": e.weight,
                    "source": e.source,
                    "note": e.note,
                }
            )

    # Rank exact text matches and single characters first
    results.sort(key=lambda r: (0 if r["text"] == q else 1, 0 if r["type"] == "char" else 1, r["text"], r["pengim"]))
    return results


def compare_accents(
    accent_a: str,
    accent_b: str,
    data_dir: Path = DATA_DIR,
    config_dir: Path = CONFIG_DIR,
    entry_type: str = "all",
) -> dict:
    """Compare headwords and readings between two accents."""
    accent_ids = canonical_accent_ids(config_dir)
    for acc in (accent_a, accent_b):
        if acc not in accent_ids:
            raise ValueError(f"Unknown accent {acc!r} (valid: {', '.join(accent_ids)})")

    entries: list[LexiconEntry] = []
    if entry_type in ("all", "char"):
        entries.extend(load_tsv(data_dir / "characters.tsv", CHAR_COLUMNS))
    if entry_type in ("all", "phrase"):
        entries.extend(load_tsv(data_dir / "phrases.tsv", PHRASE_COLUMNS))

    map_a: dict[str, set[str]] = defaultdict(set)
    map_b: dict[str, set[str]] = defaultdict(set)
    for e in entries:
        expanded = set(expand_accents(e.accents, accent_ids))
        if accent_a in expanded:
            map_a[e.text].add(e.pengim)
        if accent_b in expanded:
            map_b[e.text].add(e.pengim)

    keys_a, keys_b = set(map_a), set(map_b)
    shared = sorted(keys_a & keys_b)
    only_a = sorted(keys_a - keys_b)
    only_b = sorted(keys_b - keys_a)

    identical_count = 0
    differing: list[dict] = []
    for text in shared:
        if map_a[text] == map_b[text]:
            identical_count += 1
        else:
            differing.append(
                {
                    "text": text,
                    accent_a: sorted(map_a[text]),
                    accent_b: sorted(map_b[text]),
                }
            )

    return {
        "accent_a": accent_a,
        "accent_b": accent_b,
        "count_a": len(keys_a),
        "count_b": len(keys_b),
        "shared_identical": identical_count,
        "shared_differing": len(differing),
        "only_a_count": len(only_a),
        "only_b_count": len(only_b),
        "differing": differing,
        "only_a": only_a,
        "only_b": only_b,
    }


def _parse_tsv_text(content: str, expected_columns: tuple[str, ...]) -> list[LexiconEntry]:
    lines = content.splitlines()
    if not lines:
        return []
    header = tuple(lines[0].split("\t"))
    if header != expected_columns:
        raise ValueError(f"Header mismatch: expected {expected_columns}, got {header}")
    out: list[LexiconEntry] = []
    for lineno, line in enumerate(lines[1:], start=2):
        if not line:
            continue
        parts = line.split("\t")
        if len(parts) != len(expected_columns):
            raise ValueError(f"Line {lineno}: expected {len(expected_columns)} columns, got {len(parts)}")
        out.append(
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
    return out


def diff_datasets(
    base_chars: list[LexiconEntry],
    base_phrases: list[LexiconEntry],
    head_chars: list[LexiconEntry],
    head_phrases: list[LexiconEntry],
) -> dict:
    """Compute a semantic diff between two snapshots of (characters, phrases)."""
    def diff_table(base: list[LexiconEntry], head: list[LexiconEntry]) -> dict:
        base_map = {(e.text, e.pengim): e for e in base}
        head_map = {(e.text, e.pengim): e for e in head}
        base_keys, head_keys = set(base_map), set(head_map)

        added = [head_map[k] for k in sorted(head_keys - base_keys)]
        removed = [base_map[k] for k in sorted(base_keys - head_keys)]
        changed: list[dict] = []
        for k in sorted(base_keys & head_keys):
            b, h = base_map[k], head_map[k]
            diffs = {}
            for field in ("accents", "layer", "weight", "source", "note"):
                if getattr(b, field) != getattr(h, field):
                    diffs[field] = {"old": getattr(b, field), "new": getattr(h, field)}
            if diffs:
                changed.append({"text": h.text, "pengim": h.pengim, "changes": diffs})

        base_texts = {e.text for e in base}
        head_texts = {e.text for e in head}
        return {
            "added_rows": len(added),
            "removed_rows": len(removed),
            "changed_rows": len(changed),
            "added_unique": len(head_texts - base_texts),
            "removed_unique": len(base_texts - head_texts),
            "added_sample": [{"text": e.text, "pengim": e.pengim, "accents": e.accents, "source": e.source} for e in added],
            "removed_sample": [{"text": e.text, "pengim": e.pengim, "accents": e.accents, "source": e.source} for e in removed],
            "changed_sample": changed,
        }

    return {
        "characters": diff_table(base_chars, head_chars),
        "phrases": diff_table(base_phrases, head_phrases),
    }


def load_git_snapshot(git_ref: str, repo_root: Path = REPO_ROOT) -> tuple[list[LexiconEntry], list[LexiconEntry]]:
    """Load data/characters.tsv and data/phrases.tsv from a Git ref (e.g. origin/main, HEAD~1)."""
    def show(rel_path: str) -> str:
        proc = subprocess.run(
            ["git", "show", f"{git_ref}:{rel_path}"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"git show {git_ref}:{rel_path} failed: {proc.stderr.strip()}")
        return proc.stdout

    chars = _parse_tsv_text(show("data/characters.tsv"), CHAR_COLUMNS)
    phrases = _parse_tsv_text(show("data/phrases.tsv"), PHRASE_COLUMNS)
    return chars, phrases


def _print_search(results: list[dict], limit: int, show_preview: bool, config_dir: Path) -> None:
    if not results:
        print("No matching entries found.")
        return
    shown = results[:limit]
    print(f"Found {len(results)} entry/entries (showing {len(shown)}):\n")
    print(f"{'Type':<6}  {'Text':<6}  {'Pengim':<18}  {'Accents':<28}  {'Layer':<5}  {'Wt':<4}  {'Source':<15}  Note")
    print("-" * 105)
    for r in shown:
        print(
            f"{r['type']:<6}  {r['text']:<6}  {r['pengim']:<18}  {r['accents']:<28}  "
            f"{r['layer']:<5}  {r['weight']:<4}  {r['source']:<15}  {r['note']}"
        )
    if show_preview:
        seen_codes: set[tuple[str, str]] = set()
        print("\n4-Frontend Preview:")
        for r in shown[:10]:
            key = (r["pengim"], r["layer"])
            if key in seen_codes:
                continue
            seen_codes.add(key)
            print(f"\n  {r['text']} — {r['pengim']}" + (f" [{r['layer']}]" if r["layer"] else ""))
            for fe in preview_reading(r["pengim"], r["layer"], config_dir):
                print(
                    f"    {fe['zh_name']:<6} ({fe['id']:<6}): "
                    f"comment={fe['comment']:<20}  key={fe['toneless_key']:<18}  tone={fe['tone_key']}"
                )


def _print_preview(pengim: str, layer: str, all_accents: bool, config_dir: Path) -> None:
    rows = preview_reading(pengim, layer, config_dir)
    print(f"Canonical Peng'im: {pengim}" + (f"  (layer={layer})" if layer else ""))
    print()
    print(f"{'Frontend':<12}  {'ID':<7}  {'Comment':<22}  {'Standard Key':<18}  {'With-Tone Key'}")
    print("-" * 86)
    for fe in rows:
        print(
            f"{fe['zh_name']:<10}  {fe['id']:<7}  {fe['comment']:<22}  "
            f"{fe['toneless_key']:<18}  {fe['tone_key']}"
        )
    if all_accents:
        print("\n6-Accent Phonological Adaptation Preview:")
        for acc in load_accents(config_dir):
            adapted = adapt_pengim_for_accent(pengim, acc["id"])
            marker = "" if adapted == pengim else "  *"
            print(f"  {acc['zh_name']} ({acc['en_name']:<7} / {acc['id']:<8}): {adapted}{marker}")


def _print_compare(report: dict, limit: int) -> None:
    a, b = report["accent_a"], report["accent_b"]
    print(f"Comparing {a} vs {b}:")
    print(f"  {a} headwords: {report['count_a']:,}   |   {b} headwords: {report['count_b']:,}")
    print(
        f"  Shared identical: {report['shared_identical']:,}   |   "
        f"Shared differing: {report['shared_differing']:,}   |   "
        f"Only {a}: {report['only_a_count']:,}   |   Only {b}: {report['only_b_count']:,}"
    )
    if report["differing"]:
        shown = report["differing"][:limit]
        print(f"\nDiffering readings (showing {len(shown)} of {report['shared_differing']}):")
        print(f"  {'Text':<8}  {a:<26}  {b}")
        print("  " + "-" * 64)
        for row in shown:
            print(f"  {row['text']:<8}  {', '.join(row[a]):<26}  {', '.join(row[b])}")
    if report["only_a"]:
        print(f"\nOnly in {a} (first {min(limit, len(report['only_a']))}): {' '.join(report['only_a'][:limit])}")
    if report["only_b"]:
        print(f"Only in {b} (first {min(limit, len(report['only_b']))}): {' '.join(report['only_b'][:limit])}")


def _print_diff(report: dict, limit: int) -> None:
    for section in ("characters", "phrases"):
        s = report[section]
        print(
            f"[{section}] +{s['added_rows']:,} rows (+{s['added_unique']:,} unique), "
            f"-{s['removed_rows']:,} rows (-{s['removed_unique']:,} unique), "
            f"~{s['changed_rows']:,} modified"
        )
        for item in s["added_sample"][:limit]:
            print(f"  + {item['text']}\t{item['pengim']}\t{item['accents']}\t({item['source']})")
        for item in s["removed_sample"][:limit]:
            print(f"  - {item['text']}\t{item['pengim']}\t{item['accents']}\t({item['source']})")
        for item in s["changed_sample"][:limit]:
            changes_str = ", ".join(
                f"{k}: {v['old']!r}->{v['new']!r}" for k, v in item["changes"].items()
            )
            print(f"  ~ {item['text']}\t{item['pengim']}\t{changes_str}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--config-dir", type=Path, default=CONFIG_DIR)
    sub = parser.add_subparsers(dest="command", required=True)

    p_search = sub.add_parser("search", help="Search lexicon by Chinese character/phrase or Peng'im")
    p_search.add_argument("query", help="Chinese text or Peng'im syllable(s), with or without tone")
    p_search.add_argument("--accent", default=None, help="Filter to a specific accent ID")
    p_search.add_argument("--type", dest="entry_type", choices=("all", "char", "phrase"), default="all")
    p_search.add_argument("--source", default=None, help="Filter by provenance source tag")
    p_search.add_argument("--layer", default=None, help="Filter by layer tag (L,C,B,S,J,H,F,T)")
    p_search.add_argument("--exact", action="store_true", help="Exact headword match only")
    p_search.add_argument("--preview", action="store_true", help="Show 4-frontend rendering for top matches")
    p_search.add_argument("--limit", type=int, default=30)
    p_search.add_argument("--json", action="store_true", dest="as_json")

    p_preview = sub.add_parser("preview", help="Preview a canonical Peng'im reading across all 4 frontends")
    p_preview.add_argument("pengim", help="Canonical Peng'im string with tone digits (e.g. 'ziah8 bung7')")
    p_preview.add_argument("--layer", default="", help="Optional layer tag(s), e.g. 'C,B'")
    p_preview.add_argument("--all-accents", action="store_true", help="Also preview 6-accent phonological adaptation")
    p_preview.add_argument("--json", action="store_true", dest="as_json")

    p_cmp = sub.add_parser("compare", help="Compare two accents side by side")
    p_cmp.add_argument("accent_a", help="First accent ID (e.g. dieziu)")
    p_cmp.add_argument("accent_b", help="Second accent ID (e.g. dioion)")
    p_cmp.add_argument("--type", dest="entry_type", choices=("all", "char", "phrase"), default="all")
    p_cmp.add_argument("--limit", type=int, default=30)
    p_cmp.add_argument("--json", action="store_true", dest="as_json")

    p_diff = sub.add_parser("diff", help="Semantic lexicon diff against a Git ref or another data directory")
    group = p_diff.add_mutually_exclusive_group(required=True)
    group.add_argument("--git", dest="git_ref", help="Git ref to diff against (e.g. HEAD~1, origin/main)")
    group.add_argument("--base-dir", type=Path, help="Base data directory containing characters.tsv & phrases.tsv")
    p_diff.add_argument("--limit", type=int, default=20)
    p_diff.add_argument("--json", action="store_true", dest="as_json")

    args = parser.parse_args()

    try:
        if args.command == "search":
            results = search_entries(
                args.query,
                data_dir=args.data_dir,
                config_dir=args.config_dir,
                accent=args.accent,
                entry_type=args.entry_type,
                source=args.source,
                layer=args.layer,
                exact=args.exact,
            )
            if args.as_json:
                print(json.dumps(results[: args.limit], ensure_ascii=False, indent=2))
            else:
                _print_search(results, args.limit, args.preview, args.config_dir)
            return 0

        if args.command == "preview":
            rows = preview_reading(args.pengim, layer=args.layer, config_dir=args.config_dir)
            if args.as_json:
                payload: dict = {"pengim": args.pengim, "layer": args.layer, "frontends": rows}
                if args.all_accents:
                    payload["accents"] = {
                        a["id"]: adapt_pengim_for_accent(args.pengim, a["id"])
                        for a in load_accents(args.config_dir)
                    }
                print(json.dumps(payload, ensure_ascii=False, indent=2))
            else:
                _print_preview(args.pengim, args.layer, args.all_accents, args.config_dir)
            return 0

        if args.command == "compare":
            report = compare_accents(
                args.accent_a,
                args.accent_b,
                data_dir=args.data_dir,
                config_dir=args.config_dir,
                entry_type=args.entry_type,
            )
            if args.as_json:
                print(json.dumps(report, ensure_ascii=False, indent=2))
            else:
                _print_compare(report, args.limit)
            return 0

        if args.command == "diff":
            head_chars = load_tsv(args.data_dir / "characters.tsv", CHAR_COLUMNS)
            head_phrases = load_tsv(args.data_dir / "phrases.tsv", PHRASE_COLUMNS)
            if args.git_ref:
                base_chars, base_phrases = load_git_snapshot(args.git_ref)
            else:
                base_chars = load_tsv(args.base_dir / "characters.tsv", CHAR_COLUMNS)
                base_phrases = load_tsv(args.base_dir / "phrases.tsv", PHRASE_COLUMNS)
            report = diff_datasets(base_chars, base_phrases, head_chars, head_phrases)
            if args.as_json:
                print(json.dumps(report, ensure_ascii=False, indent=2))
            else:
                _print_diff(report, args.limit)
            return 0
    except (ValueError, RuntimeError, FileNotFoundError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
