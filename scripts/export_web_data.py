#!/usr/bin/env python3
"""Export canonical pengim-ime data into compact static JSON files for the website.

Outputs (by default into website/public/data/):
  - meta.json: accents, frontends, layer definitions, metrics, release version
  - lexicon.json: compact bitmask-encoded characters & phrases with Teochew frequency scores

Uses only Python 3's standard library so the repository's zero-dependency toolchain
is preserved.
"""

from __future__ import annotations

import argparse
import json
import subprocess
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
    LexiconEntry,
    canonical_accent_ids,
    expand_accents,
    load_accents,
    load_frontends,
    load_tsv,
)
from stats import compute_metrics

DEFAULT_OUTPUT_DIR = REPO_ROOT / "website" / "public" / "data"
REFERENCE_DICT_PATH = REPO_ROOT / "reference" / "dieghv_dictionary.tsv"

# Source priority bonus for everyday Teochew ranking in the browser sandbox.
SOURCE_RANK_BONUS = {
    "community": 90,
    "lpc": 75,
    "dieghv-ext": 70,
    "dieghv": 55,
    "hokkien-writing": 45,
    "openteochew": 10,
}

# Curated ultra-common everyday Chinese/Teochew single characters so basic
# typing in the browser sandbox (which lacks Rime's full essay.txt) puts
# natural everyday words at the top of candidate lists.
COMMON_CORE_CHARS = (
    "我汝伊人個的是係有無料唔勿好大小多少㩼來去食飯茶話呾看聽知"
    "做呢乜誰何邊處厝門路車水火天地日月年時今明昨早晚春秋冬夏東西"
    "南北中上下前後左右內外開關出入起落行跑坐立企愛想欲要會能可以"
    "給把被在從到和與同跟就都也還又再很太最真假新舊老少男女父母爸"
    "媽兄姊弟妹仔孫公婆叔伯姑姨舅家己親朋好友師生學工農商買賣錢銀"
    "物事心手腳骹頭目耳口鼻牙舌面身骨肉血氣力聲色香味甜苦酸辣鹹冷"
    "熱暖涼風雨雷電雲霧雪冰山河海江湖溪田園花草樹木竹米麵粉粿粥湯"
    "魚蝦蟹肉蛋菜瓜果豆酒糖鹽油醬醋衣褲鞋帽被床桌椅碗筷杯盤鍋刀筆"
    "紙書字畫詩歌戲琴棋球網電燈機話船橋城村街巷店館院堂樓房室窗牆"
    "屋瓦磚石土沙金銀銅鐵玉珠紅黃藍綠白黑青紫灰粉一二三四五六七八"
    "九十百千萬億零兩第幾半全每各別這那此彼怎為因所但而或若雖如像"
    "比向對為替於之乎者也矣焉哉潮州汕頭澄海饒平揭陽潮陽普寧惠來南"
    "澳廣東福建香港臺灣新加坡馬來西亞泰國印尼越南美國澳洲法國英國"
    "平音拼讀寫輸入法詞典字典語言文字正俗本借訓合臺"
)
COMMON_CORE_SET = set(COMMON_CORE_CHARS)


def detect_latest_version(repo_root: Path = REPO_ROOT) -> str:
    """Detect latest git tag (e.g. v0.1.0), falling back to v0.1.0."""
    try:
        res = subprocess.run(
            ["git", "describe", "--tags", "--abbrev=0"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            check=False,
        )
        tag = res.stdout.strip()
        if res.returncode == 0 and tag:
            return tag
    except OSError:
        pass
    return "v0.1.0"


def load_dieghv_homophone_ranks(path: Path = REFERENCE_DICT_PATH) -> dict[str, int]:
    """Derive a best homophone-position rank (0 = most common in its group) from 1983 dictionary."""
    if not path.exists():
        return {}
    best_rank: dict[str, int] = {}
    pos = 0
    with path.open(encoding="utf-8", newline="") as f:
        header = f.readline()
        if not header:
            return {}
        for raw in f:
            parts = raw.rstrip("\r\n").split("\t")
            if len(parts) < 4:
                continue
            rhyme, initial, tone, headword = parts[0], parts[1], parts[2], parts[3].strip()
            if rhyme or initial or tone:
                pos = 0
            if headword:
                char = headword[0]
                if char not in best_rank or pos < best_rank[char]:
                    best_rank[char] = pos
                pos += 1
    return best_rank


def parse_weight_value(weight: str) -> int:
    """Convert Rime weight string ('200', '50%') to a comparable numeric score."""
    if not weight:
        return 0
    if weight.endswith("%"):
        try:
            pct = int(weight[:-1])
            return max(0, pct - 100)  # e.g. 10% -> -90 penalty (capped at 0 below)
        except ValueError:
            return 0
    try:
        return int(weight)
    except ValueError:
        return 0


def compute_char_score(
    entry: LexiconEntry,
    phrase_char_freq: Counter[str],
    homophone_ranks: dict[str, int],
) -> int:
    """Compute a deterministic everyday-usage ranking score for browser IME candidates."""
    score = 0
    ch = entry.text
    cp = ord(ch)

    # 1. Explicit weight in characters.tsv
    if entry.weight:
        if entry.weight.endswith("%"):
            pct = int(entry.weight[:-1])
            if pct < 100:
                score -= (100 - pct)
            else:
                score += pct
        else:
            score += min(400, int(entry.weight))

    # 2. Frequency inside curated Teochew phrases (strongest vernacular signal)
    pf = phrase_char_freq.get(ch, 0)
    if pf:
        score += min(260, 45 + pf * 18)

    # 3. Core everyday Teochew/Chinese character set
    if ch in COMMON_CORE_SET:
        score += 120

    # 4. Position inside 1983 《潮州音字典》 homophone group (earlier = more common)
    hr = homophone_ranks.get(ch)
    if hr is not None:
        score += max(5, 70 - hr * 8)

    # 5. Source quality bonus
    score += SOURCE_RANK_BONUS.get(entry.source, 0)

    # 6. Layer bonus (colloquial / original characters are especially prized in Teochew IME)
    if entry.layer:
        layers = set(entry.layer.split(","))
        if "C" in layers:
            score += 35
        if "B" in layers:
            score += 20

    # 7. Basic CJK Unified Ideographs vs rare Extension A/B/C glyphs
    if 0x4E00 <= cp <= 0x9FFF:
        score += 30
    elif cp > 0xFFFF:
        score -= 15

    return max(1, score)


def compute_phrase_score(entry: LexiconEntry) -> int:
    """Compute ranking score for multi-character Teochew phrases."""
    score = 180
    if entry.weight and not entry.weight.endswith("%"):
        score += min(300, int(entry.weight))
    score += SOURCE_RANK_BONUS.get(entry.source, 0)
    if entry.layer and "C" in entry.layer.split(","):
        score += 40
    return score


def encode_accent_mask(expr: str, accent_ids: tuple[str, ...]) -> int:
    """Encode an accent expression into an integer bitmask matching canonical accent order."""
    expanded = expand_accents(expr, accent_ids)
    mask = 0
    for acc in expanded:
        idx = accent_ids.index(acc)
        mask |= 1 << idx
    return mask


def compact_row(
    text: str,
    pengim: str,
    mask: int,
    score: int,
    layer: str,
    src_idx: int,
    note: str,
) -> list:
    """Pack a lexicon row into a minimal JSON tuple (omitting trailing empty values)."""
    row: list = [text, pengim, mask, score, src_idx]
    if note:
        row.extend([layer, note])
    elif layer:
        row.append(layer)
    return row


def build_web_data(
    data_dir: Path = DATA_DIR,
    config_dir: Path = CONFIG_DIR,
    reference_dict_path: Path = REFERENCE_DICT_PATH,
    version: str | None = None,
) -> tuple[dict, dict]:
    """Build (meta_payload, lexicon_payload) dicts from canonical repo sources."""
    accents = load_accents(config_dir)
    frontends = load_frontends(config_dir)
    accent_ids = canonical_accent_ids(config_dir)
    chars = load_tsv(data_dir / "characters.tsv", CHAR_COLUMNS)
    phrases = load_tsv(data_dir / "phrases.tsv", PHRASE_COLUMNS)
    metrics = compute_metrics(data_dir, config_dir)

    phrase_char_freq: Counter[str] = Counter()
    for p in phrases:
        for ch in set(p.text):
            phrase_char_freq[ch] += 1

    homophone_ranks = load_dieghv_homophone_ranks(reference_dict_path)

    sources_seen: list[str] = []
    source_to_idx: dict[str, int] = {}

    def get_source_idx(src: str) -> int:
        key = src or ""
        if key not in source_to_idx:
            source_to_idx[key] = len(sources_seen)
            sources_seen.append(key)
        return source_to_idx[key]

    char_rows = []
    for e in chars:
        mask = encode_accent_mask(e.accents, accent_ids)
        score = compute_char_score(e, phrase_char_freq, homophone_ranks)
        src_idx = get_source_idx(e.source)
        char_rows.append(
            compact_row(e.text, e.pengim, mask, score, e.layer, src_idx, e.note)
        )

    phrase_rows = []
    for e in phrases:
        mask = encode_accent_mask(e.accents, accent_ids)
        score = compute_phrase_score(e)
        src_idx = get_source_idx(e.source)
        phrase_rows.append(
            compact_row(e.text, e.pengim, mask, score, e.layer, src_idx, e.note)
        )

    resolved_version = version or detect_latest_version()

    meta_payload = {
        "version": resolved_version,
        "repo": "CharKwayTeow/pengim-ime",
        "accents": accents,
        "frontends": frontends,
        "layers": [
            {"code": code, "zh": LAYER_LABELS[code]} for code in LAYER_ORDER
        ],
        "metrics": metrics,
    }

    lexicon_payload = {
        "schema": "pengim-web-lexicon-v1",
        "accents": list(accent_ids),
        "sources": sources_seen,
        # Row format: [text, pengim, accentMask, rankScore, sourceIdx, layer?, note?]
        "chars": char_rows,
        "phrases": phrase_rows,
    }
    return meta_payload, lexicon_payload


def export_web_data(
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    data_dir: Path = DATA_DIR,
    config_dir: Path = CONFIG_DIR,
    reference_dict_path: Path = REFERENCE_DICT_PATH,
    version: str | None = None,
) -> tuple[Path, Path]:
    """Write meta.json and lexicon.json to output_dir."""
    meta_payload, lexicon_payload = build_web_data(
        data_dir=data_dir,
        config_dir=config_dir,
        reference_dict_path=reference_dict_path,
        version=version,
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    meta_path = output_dir / "meta.json"
    lexicon_path = output_dir / "lexicon.json"

    meta_path.write_text(
        json.dumps(meta_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    # Compact minified JSON for fast static CDN delivery
    lexicon_path.write_text(
        json.dumps(lexicon_payload, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    return meta_path, lexicon_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Export pengim-ime canonical lexicon to compact web JSON assets."
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help=f"Directory to write meta.json and lexicon.json (default: {DEFAULT_OUTPUT_DIR})",
    )
    parser.add_argument(
        "--version",
        default=None,
        help="Release version tag to embed in meta.json (default: latest git tag)",
    )
    args = parser.parse_args(argv)

    meta_path, lexicon_path = export_web_data(
        output_dir=args.output_dir,
        version=args.version,
    )
    meta_kb = meta_path.stat().st_size / 1024
    lex_kb = lexicon_path.stat().st_size / 1024
    print(f"Exported {meta_path} ({meta_kb:.1f} KB)")
    print(f"Exported {lexicon_path} ({lex_kb:.1f} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
