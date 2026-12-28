#!/usr/bin/env python3
"""Compute lexicon coverage metrics and auto-update Markdown/JSON summaries."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

from common import (
    CHAR_COLUMNS,
    CONFIG_DIR,
    DATA_DIR,
    LAYER_LABELS,
    LAYER_ORDER,
    PHRASE_COLUMNS,
    REPO_ROOT,
    canonical_accent_ids,
    expand_accents,
    load_accents,
    load_frontends,
    load_tsv,
    parse_layers,
)

METRICS_START = "<!-- METRICS:START -->"
METRICS_END = "<!-- METRICS:END -->"
METRICS_BLOCK_RE = re.compile(
    rf"{re.escape(METRICS_START)}.*?{re.escape(METRICS_END)}",
    re.DOTALL,
)


def compute_metrics(
    data_dir: Path = DATA_DIR, config_dir: Path = CONFIG_DIR
) -> dict:
    accents = load_accents(config_dir)
    frontends = load_frontends(config_dir)
    accent_ids = canonical_accent_ids(config_dir)

    char_entries = load_tsv(data_dir / "characters.tsv", CHAR_COLUMNS)
    phrase_entries = load_tsv(data_dir / "phrases.tsv", PHRASE_COLUMNS)

    all_unique_chars = {e.text for e in char_entries}
    all_unique_phrases = {e.text for e in phrase_entries}

    chars_by_accent: dict[str, set[str]] = {a: set() for a in accent_ids}
    char_rows_by_accent: dict[str, int] = {a: 0 for a in accent_ids}
    phrases_by_accent: dict[str, set[str]] = {a: set() for a in accent_ids}
    phrase_rows_by_accent: dict[str, int] = {a: 0 for a in accent_ids}

    source_counts_chars: Counter[str] = Counter()
    source_counts_phrases: Counter[str] = Counter()
    layer_counts_chars: Counter[str] = Counter()
    layer_counts_phrases: Counter[str] = Counter()

    for e in char_entries:
        source_counts_chars[e.source or "(unspecified)"] += 1
        layers = parse_layers(e.layer)
        if not layers:
            layer_counts_chars["(unmarked)"] += 1
        else:
            for tag in layers:
                layer_counts_chars[tag] += 1
        for acc in expand_accents(e.accents, accent_ids):
            chars_by_accent[acc].add(e.text)
            char_rows_by_accent[acc] += 1

    for e in phrase_entries:
        source_counts_phrases[e.source or "(unspecified)"] += 1
        layers = parse_layers(e.layer)
        if not layers:
            layer_counts_phrases["(unmarked)"] += 1
        else:
            for tag in layers:
                layer_counts_phrases[tag] += 1
        for acc in expand_accents(e.accents, accent_ids):
            phrases_by_accent[acc].add(e.text)
            phrase_rows_by_accent[acc] += 1

    chars_in_all_accents = set.intersection(*(chars_by_accent[a] for a in accent_ids))
    phrases_in_all_accents = set.intersection(*(phrases_by_accent[a] for a in accent_ids))

    per_accent = []
    for a in accents:
        aid = a["id"]
        per_accent.append(
            {
                "id": aid,
                "zh_name": a["zh_name"],
                "en_name": a["en_name"],
                "unique_chars": len(chars_by_accent[aid]),
                "char_readings": char_rows_by_accent[aid],
                "unique_phrases": len(phrases_by_accent[aid]),
                "phrase_readings": phrase_rows_by_accent[aid],
            }
        )

    return {
        "totals": {
            "unique_chars": len(all_unique_chars),
            "canonical_char_rows": len(char_entries),
            "unique_phrases": len(all_unique_phrases),
            "canonical_phrase_rows": len(phrase_entries),
            "chars_in_all_accents": len(chars_in_all_accents),
            "phrases_in_all_accents": len(phrases_in_all_accents),
            "accents": len(accents),
            "frontends": len(frontends),
            "tone_modes": 2,
            "rime_schemas": len(accents) * len(frontends) * 2,
        },
        "per_accent": per_accent,
        "by_source": {
            "characters": dict(sorted(source_counts_chars.items())),
            "phrases": dict(sorted(source_counts_phrases.items())),
        },
        "by_layer": {
            "characters": dict(layer_counts_chars),
            "phrases": dict(layer_counts_phrases),
        },
    }


def render_summary_zh(m: dict) -> str:
    t = m["totals"]
    lines = [
        f"- **收錄不重複單字**：**{t['unique_chars']:,}** 字（統一字表 {t['canonical_char_rows']:,} 條讀音，其中 {t['chars_in_all_accents']:,} 字覆蓋全部 {t['accents']} 種口音）",
        f"- **收錄不重複潮語詞彙**：**{t['unique_phrases']:,}** 詞（統一詞表 {t['canonical_phrase_rows']:,} 條讀音，其中 {t['phrases_in_all_accents']:,} 詞覆蓋全部 {t['accents']} 種口音）",
        f"- **支援方案**：**{t['accents']}** 種口音 × **{t['frontends']}** 種拼寫方案 × **{t['tone_modes']}** 種聲調模式（免調／帶調）＝ **{t['rime_schemas']}** 個 Rime 輸入方案",
        "",
        "| 口音 | 代號 | 支援單字數 | 單字讀音數 | 支援潮語詞彙數 | 詞彙讀音數 |",
        "| :--- | :--- | ---: | ---: | ---: | ---: |",
    ]
    for row in m["per_accent"]:
        lines.append(
            f"| {row['zh_name']}（{row['en_name']}） | `{row['id']}` | "
            f"{row['unique_chars']:,} | {row['char_readings']:,} | "
            f"{row['unique_phrases']:,} | {row['phrase_readings']:,} |"
        )
    return "\n".join(lines)


def render_summary_en(m: dict) -> str:
    t = m["totals"]
    lines = [
        f"- **Total unique characters:** **{t['unique_chars']:,}** ({t['canonical_char_rows']:,} canonical rows; {t['chars_in_all_accents']:,} covered across all {t['accents']} accents)",
        f"- **Total unique Teochew phrases:** **{t['unique_phrases']:,}** ({t['canonical_phrase_rows']:,} canonical rows; {t['phrases_in_all_accents']:,} covered across all {t['accents']} accents)",
        f"- **Rime schemas generated:** **{t['accents']}** accents × **{t['frontends']}** frontends × **{t['tone_modes']}** tone modes (toneless / with tones) = **{t['rime_schemas']}** schemas",
        "",
        "| Accent | ID | Unique Chars | Char Readings | Unique Phrases | Phrase Readings |",
        "| :--- | :--- | ---: | ---: | ---: | ---: |",
    ]
    for row in m["per_accent"]:
        lines.append(
            f"| {row['en_name']} ({row['zh_name']}) | `{row['id']}` | "
            f"{row['unique_chars']:,} | {row['char_readings']:,} | "
            f"{row['unique_phrases']:,} | {row['phrase_readings']:,} |"
        )
    return "\n".join(lines)


def render_metrics_doc(m: dict) -> str:
    lines = [
        "# 詞庫統計指標（Lexicon Metrics）",
        "",
        "> 本頁由 [`scripts/stats.py`](../scripts/stats.py) 自動生成，請勿手動修改。更新方式：`python3 scripts/stats.py --update`。",
        "",
        "## 總覽與各口音覆蓋（Overview & Per-Accent Coverage）",
        "",
        render_summary_zh(m),
        "",
        "## 資料來源分佈（By Source）",
        "",
        "| 來源 (`source`) | 單字條目數 | 詞彙條目數 |",
        "| :--- | ---: | ---: |",
    ]
    sources = sorted(
        set(m["by_source"]["characters"].keys())
        | set(m["by_source"]["phrases"].keys())
    )
    for src in sources:
        c_cnt = m["by_source"]["characters"].get(src, 0)
        p_cnt = m["by_source"]["phrases"].get(src, 0)
        lines.append(f"| `{src}` | {c_cnt:,} | {p_cnt:,} |")

    lines.extend(
        [
            "",
            "## 文白與用字標記分佈（By Layer Tag）",
            "",
            "| 標記 (`layer`) | 說明 | 單字條目數 | 詞彙條目數 |",
            "| :--- | :--- | ---: | ---: |",
        ]
    )
    for code in LAYER_ORDER:
        c_cnt = m["by_layer"]["characters"].get(code, 0)
        p_cnt = m["by_layer"]["phrases"].get(code, 0)
        lines.append(f"| `{code}` | {LAYER_LABELS[code]} | {c_cnt:,} | {p_cnt:,} |")
    lines.append(
        f"| *(未標記)* | 尚待標註的基礎字表條目 | "
        f"{m['by_layer']['characters'].get('(unmarked)', 0):,} | "
        f"{m['by_layer']['phrases'].get('(unmarked)', 0):,} |"
    )
    lines.append("")
    return "\n".join(lines)


def replace_metrics_block(text: str, replacement_body: str) -> str:
    block = f"{METRICS_START}\n{replacement_body}\n{METRICS_END}"
    if not METRICS_BLOCK_RE.search(text):
        raise ValueError(f"Missing {METRICS_START} ... {METRICS_END} markers")
    return METRICS_BLOCK_RE.sub(block, text, count=1)


def update_or_check_files(
    m: dict, repo_root: Path = REPO_ROOT, check_only: bool = False
) -> list[str]:
    """Update (or check) README.md, README.en.md, docs/METRICS.md, and docs/metrics.json."""
    stale: list[str] = []

    targets: list[tuple[Path, str]] = [
        (repo_root / "docs" / "METRICS.md", render_metrics_doc(m)),
        (
            repo_root / "docs" / "metrics.json",
            json.dumps(m, ensure_ascii=False, indent=2) + "\n",
        ),
    ]

    for rel, body in (
        ("README.md", render_summary_zh(m)),
        ("README.en.md", render_summary_en(m)),
    ):
        path = repo_root / rel
        if path.exists():
            current = path.read_text(encoding="utf-8")
            if METRICS_START in current and METRICS_END in current:
                targets.append((path, replace_metrics_block(current, body)))

    for path, expected in targets:
        existing = path.read_text(encoding="utf-8") if path.exists() else None
        if existing != expected:
            stale.append(str(path.relative_to(repo_root)))
            if not check_only:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(expected, encoding="utf-8", newline="\n")

    return stale


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--format",
        choices=("zh", "en", "json", "release"),
        default="zh",
        help="Output format for stdout",
    )
    parser.add_argument(
        "--update",
        action="store_true",
        help="Update README.md, README.en.md, docs/METRICS.md, and docs/metrics.json in place",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Exit non-zero if committed metrics docs are out of date",
    )
    args = parser.parse_args()

    metrics = compute_metrics()

    if args.update or args.check:
        stale = update_or_check_files(metrics, check_only=args.check)
        if args.check:
            if stale:
                print(
                    "Metrics files are out of date: "
                    + ", ".join(stale)
                    + "\nRun: python3 scripts/stats.py --update",
                    file=sys.stderr,
                )
                return 1
            print("All metrics files are up to date.")
            return 0
        if stale:
            print("Updated metrics in: " + ", ".join(stale))
        else:
            print("Metrics files already up to date.")
        return 0

    if args.format == "json":
        print(json.dumps(metrics, ensure_ascii=False, indent=2))
    elif args.format == "en":
        print(render_summary_en(metrics))
    elif args.format == "release":
        print("### 詞庫收錄統計（Lexicon Metrics）\n")
        print(render_summary_zh(metrics))
    else:
        print(render_summary_zh(metrics))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
