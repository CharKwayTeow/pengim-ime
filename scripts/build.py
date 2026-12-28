#!/usr/bin/env python3
"""Compile canonical pengim-ime data/*.tsv + config/*.json into Rime artifacts and release ZIPs."""

from __future__ import annotations

import argparse
import hashlib
import re
import shutil
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from common import (
    CHAR_COLUMNS,
    CONFIG_DIR,
    DATA_DIR,
    PHRASE_COLUMNS,
    REPO_ROOT,
    LexiconEntry,
    canonical_accent_ids,
    expand_accents,
    load_accents,
    load_frontends,
    load_tsv,
    parse_layers,
)
from validate import validate_dataset

PROJECT_URL = "https://github.com/CharKwayTeow/pengim-ime"
UPSTREAM_URL = "https://github.com/kahaani/dieghv"


def format_dict_code(entry: LexiconEntry) -> str:
    """Attach optional compact layer tag (e.g. '(CB)') to the final syllable for Rime comments."""
    layers = parse_layers(entry.layer)
    if not layers:
        return entry.pengim
    return f"{entry.pengim}({''.join(layers)})"


def render_dict_yaml(
    accent: dict,
    char_entries: list[LexiconEntry],
    phrase_entries: list[LexiconEntry],
    version: str,
) -> str:
    accent_id = accent["id"]
    zh_name = accent["zh_name"]
    lines = [
        "# Rime dictionary",
        "# encoding: UTF-8 w/o BOM",
        "#",
        f"# pengim-ime — 潮語拼音·{zh_name} ({accent['en_name']})",
        f"# Auto-generated from data/characters.tsv and data/phrases.tsv — do not edit manually.",
        f"# Project:  {PROJECT_URL}",
        f"# Upstream: {UPSTREAM_URL} (GPL-3.0)",
        "",
        "---",
        f"name: {accent_id}",
        f'version: "{version}"',
        "sort: by_weight",
        "use_preset_vocabulary: true",
        "...",
        "",
        "# Single characters (單字)",
    ]

    for e in char_entries:
        code = format_dict_code(e)
        if e.weight:
            lines.append(f"{e.text}\t{code}\t{e.weight}")
        else:
            lines.append(f"{e.text}\t{code}")

    if phrase_entries:
        lines.append("")
        lines.append("# Teochew phrases (潮語詞彙)")
        for e in phrase_entries:
            code = format_dict_code(e)
            if e.weight:
                lines.append(f"{e.text}\t{code}\t{e.weight}")
            else:
                lines.append(f"{e.text}\t{code}")

    return "\n".join(lines) + "\n"


def adapt_coda_merger(pair: list[str], coda_style: str) -> tuple[str, str]:
    """Adapt canonical coda-merger rule (e.g. am->ang, ep->ek) to frontend orthography."""
    src, dst = pair[0], pair[1]
    if coda_style == "bg_ee":
        # gd60 transforms p->b, k->g, e->ee before fuzzy coda mergers
        src = src.replace("e", "ee")
        dst = dst.replace("e", "ee")
        if src.endswith("p"):
            src = src[:-1] + "b"
        if dst.endswith("k"):
            dst = dst[:-1] + "g"
    return src, dst


def adapt_rule_for_tones(rule: str) -> str:
    """Adapt an end-anchored Rime xform/derive rule so an optional trailing tone digit (1-8) is preserved."""
    if not rule.startswith(("xform/", "derive/")):
        return rule
    op, pattern, repl, rest = rule.split("/", 3)
    if not pattern.endswith("$"):
        return rule
    group_count = re.compile(pattern).groups
    new_pattern = pattern[:-1] + r"([1-8]?)$"
    new_repl = f"{repl}${group_count + 1}"
    return f"{op}/{new_pattern}/{new_repl}/{rest}"


def render_schema_yaml(
    accent: dict, frontend: dict, version: str, with_tones: bool = False
) -> str:
    accent_id = accent["id"]
    tone_suffix = "_tone" if with_tones else ""
    schema_id = f"{accent_id}{frontend['suffix']}{tone_suffix}"
    display_name = (
        f"{frontend['zh_name']}·{accent['zh_name']}（帶調）"
        if with_tones
        else f"{frontend['zh_name']}·{accent['zh_name']}"
    )

    algebra_lines: list[str] = [
        "    # 忽略注釋用的文白/來源標記",
        "    - xform/\\([A-Z]+\\)//",
    ]
    if not with_tones:
        algebra_lines.extend([
            "    # 去掉聲調",
            "    - xform/[1-8]//",
        ])

    if frontend["transform_algebra"]:
        algebra_lines.append("")
        algebra_lines.append(f"    # 轉換為「{frontend['zh_name']}」拼寫")
        for rule in frontend["transform_algebra"]:
            adapted = adapt_rule_for_tones(rule) if with_tones else rule
            algebra_lines.append(f"    - {adapted}")

    if accent["coda_mergers"]:
        algebra_lines.append("")
        algebra_lines.append("    # 針對新派的模糊音")
        for pair in accent["coda_mergers"]:
            src, dst = adapt_coda_merger(pair, frontend["coda_style"])
            algebra_lines.append(f"    - derive/{src}/{dst}/")

    if frontend["extra_algebra"]:
        algebra_lines.append("")
        inserted_tone_derive = not with_tones
        for item in frontend["extra_algebra"]:
            if not inserted_tone_derive and (
                item.startswith("abbrev/") or item.startswith("# 首字母") or item.startswith("# 聲母")
            ):
                algebra_lines.append("    # 聲調可選（允許省略數字聲調 1–8）")
                algebra_lines.append("    - derive/[1-8]//")
                inserted_tone_derive = True
            if item.startswith("#"):
                algebra_lines.append(f"    {item}")
            else:
                adapted = adapt_rule_for_tones(item) if with_tones else item
                algebra_lines.append(f"    - {adapted}")
        if not inserted_tone_derive:
            algebra_lines.append("    # 聲調可選（允許省略數字聲調 1–8）")
            algebra_lines.append("    - derive/[1-8]//")
    elif with_tones:
        algebra_lines.append("")
        algebra_lines.append("    # 聲調可選（允許省略數字聲調 1–8）")
        algebra_lines.append("    - derive/[1-8]//")

    preedit_lines = [f"    - {rule}" for rule in frontend["preedit_format"]]
    comment_lines = [f"    - {rule}" for rule in frontend["comment_format"]]

    prism_line = (
        f"  prism: {schema_id}\n" if schema_id != accent_id else ""
    )
    alphabet = (
        "zyxwvutsrqponmlkjihgfedcba12345678"
        if with_tones
        else "zyxwvutsrqponmlkjihgfedcba"
    )
    initials_line = (
        "  initials: zyxwvutsrqponmlkjihgfedcba\n" if with_tones else ""
    )
    tone_desc_line = (
        "    支援選填數字聲調 1–8（如 die5、ziah8）；未輸聲調時可用空白鍵、方向鍵，或先按 ' 再按數字選字。\n"
        if with_tones
        else ""
    )

    return (
        f"# Rime schema\n"
        f"# encoding: UTF-8 w/o BOM\n"
        f"# Auto-generated by scripts/build.py — do not edit manually.\n"
        f"\n"
        f"schema:\n"
        f"  schema_id: {schema_id}\n"
        f"  name: {display_name}\n"
        f'  version: "{version}"\n'
        f"  author:\n"
        f"    - 騰達 <dieghv@126.com>\n"
        f"    - pengim-ime contributors\n"
        f"  description: |\n"
        f"    {frontend['description']}\n"
        f"{tone_desc_line}"
        f"    項目主頁：{PROJECT_URL}\n"
        f"    改編自：{UPSTREAM_URL} (GPL-3.0)\n"
        f"  dependencies:\n"
        f"    - luna_pinyin\n"
        f"\n"
        f"switches:\n"
        f"  - name: ascii_mode\n"
        f"    reset: 0\n"
        f"    states: [ 中文, 西文 ]\n"
        f"  - name: half_shape\n"
        f"    states: [ 全角, 半角 ]\n"
        f"  - name: ascii_punct\n"
        f"    states: [ ，。, ，． ]\n"
        f"  - name: simplification\n"
        f"    states: [ 漢字, 汉字 ]\n"
        f"\n"
        f"engine:\n"
        f"  processors:\n"
        f"    - ascii_composer\n"
        f"    - recognizer\n"
        f"    - key_binder\n"
        f"    - speller\n"
        f"    - punctuator\n"
        f"    - selector\n"
        f"    - navigator\n"
        f"    - express_editor\n"
        f"  segmentors:\n"
        f"    - ascii_segmentor\n"
        f"    - matcher\n"
        f"    - abc_segmentor\n"
        f"    - punct_segmentor\n"
        f"    - fallback_segmentor\n"
        f"  translators:\n"
        f"    - punct_translator\n"
        f"    - script_translator\n"
        f"    - reverse_lookup_translator\n"
        f"  filters:\n"
        f"    - simplifier\n"
        f"    - uniquifier\n"
        f"\n"
        f"speller:\n"
        f"  alphabet: {alphabet}\n"
        f"{initials_line}"
        f'  delimiter: " \'"\n'
        f"  algebra:\n"
        + "\n".join(algebra_lines)
        + "\n"
        f"\n"
        f"translator:\n"
        f"  dictionary: {accent_id}\n"
        f"{prism_line}"
        f"  spelling_hints: 5\n"
        f"  preedit_format:\n"
        + "\n".join(preedit_lines)
        + "\n"
        f"\n"
        f"  comment_format: &comment_rules\n"
        + "\n".join(comment_lines)
        + "\n"
        f"\n"
        f"reverse_lookup:\n"
        f"  dictionary: luna_pinyin\n"
        f'  prefix: "`"\n'
        f'  suffix: "\'"\n'
        f"  tips: 〔漢語拼音〕\n"
        f"  preedit_format:\n"
        f"    - xform/([nl])v/$1ü/\n"
        f"    - xform/([nl])ue/$1üe/\n"
        f"    - xform/([jqxy])v/$1u/\n"
        f"  comment_format: *comment_rules\n"
        f"\n"
        f"punctuator:\n"
        f"  import_preset: default\n"
        f"\n"
        f"key_binder:\n"
        f"  import_preset: default\n"
        f"\n"
        f"recognizer:\n"
        f"  import_preset: default\n"
        f"  patterns:\n"
        f'    reverse_lookup: "`[a-z]*\'?$"\n'
    )


def render_default_custom_yaml(schema_ids: list[str], title: str) -> str:
    lines = [
        f"# pengim-ime default.custom.yaml ({title})",
        "# Copy into your Rime user folder if you do not already have a custom default.custom.yaml.",
        "# If you already use other Rime schemas (e.g. rime-ice), merge the schema_list entries below.",
        "patch:",
        "  schema_list:",
    ]
    for sid in schema_ids:
        lines.append(f"    - schema: {sid}")
    return "\n".join(lines) + "\n"


def render_install_txt(bundle_name: str, version: str, schema_ids: list[str]) -> str:
    schemas_str = ", ".join(schema_ids)
    return (
        f"潮拼輸入法 pengim-ime ({bundle_name}) — {version}\n"
        f"項目主頁 / Project: {PROJECT_URL}\n"
        f"授權協議 / License: GPL-3.0 (forked from {UPSTREAM_URL})\n"
        f"\n"
        f"內含 Rime 方案 / Included schema(s): {schemas_str}\n"
        f"\n"
        f"聲調輸入選項（Tone-number input）：\n"
        f"- 標準方案（如 dieziu、dieziu_60）預設免輸聲調，數字鍵 1–9 固定用於選字。\n"
        f"- 帶調方案（如 dieziu_tone、dieziu_60_tone）支援選填數字聲調 1–8（如 die5、ziah8），可按 F4 / Ctrl+` 隨時切換。\n"
        f"\n"
        f"快速安裝（中文）：\n"
        f"- Windows（小狼毫 Weasel）：將所有 *.yaml 解壓到 %APPDATA%\\Rime，右鍵托盤圖標 →「重新部署」。\n"
        f"- macOS（鼠鬚管 Squirrel）：將所有 *.yaml 解壓到 ~/Library/Rime，點選菜單欄圖標 →「部署」。\n"
        f"- Linux（Fcitx5-Rime / IBus-Rime）：解壓到 ~/.local/share/fcitx5/rime 或 ~/.config/ibus/rime 後重新部署。\n"
        f"- Android（Fcitx5-Android + Rime 插件 / 同文 Trime）：複製 *.yaml 到 Rime 資料目錄並重新部署。\n"
        f"- iOS（元書輸入法 / 倉輸入法 Hamster）：在 App 內選擇「壓縮包導入新方案」直接匯入本 ZIP 後重新部署。\n"
        f"\n"
        f"注意：若您已有自訂的 default.custom.yaml，請勿直接覆蓋，只需將上方方案 ID 加入原有的 schema_list 即可。\n"
        f"完整安裝指南：{PROJECT_URL}/blob/main/docs/INSTALL.md\n"
        f"\n"
        f"Quick Install (English):\n"
        f"- Standard schemas (e.g. dieziu) are toneless so keys 1–9 always select candidates.\n"
        f"- Tone-enabled schemas (*_tone, e.g. dieziu_tone) support optional tone numbers 1–8; switch via F4 / Ctrl+`.\n"
        f"- Extract *.yaml into your Rime user folder (or import ZIP directly in iOS Hamster/Yuanshu) and Redeploy.\n"
        f"- Do not overwrite an existing customized default.custom.yaml; merge the schema_list entries instead.\n"
        f"- Full guide: {PROJECT_URL}/blob/main/docs/INSTALL.en.md\n"
    )


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_all(
    data_dir: Path = DATA_DIR,
    config_dir: Path = CONFIG_DIR,
    out_dir: Path = REPO_ROOT / "dist" / "rime",
    release_dir: Path | None = None,
    version: str | None = None,
) -> dict[str, int]:
    errors, _ = validate_dataset(data_dir=data_dir, config_dir=config_dir)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        raise RuntimeError(f"Refusing to build: {len(errors)} validation error(s).")

    if not version:
        version = datetime.now(timezone.utc).strftime("%Y.%m.%d")

    accents = load_accents(config_dir)
    frontends = load_frontends(config_dir)
    accent_ids = canonical_accent_ids(config_dir)

    char_entries = load_tsv(data_dir / "characters.tsv", CHAR_COLUMNS)
    phrase_entries = load_tsv(data_dir / "phrases.tsv", PHRASE_COLUMNS)

    chars_by_accent: dict[str, list[LexiconEntry]] = {a: [] for a in accent_ids}
    phrases_by_accent: dict[str, list[LexiconEntry]] = {a: [] for a in accent_ids}

    for e in char_entries:
        for acc in expand_accents(e.accents, accent_ids):
            chars_by_accent[acc].append(e)
    for e in phrase_entries:
        for acc in expand_accents(e.accents, accent_ids):
            phrases_by_accent[acc].append(e)

    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Generate 6 accent *.dict.yaml files
    for accent in accents:
        aid = accent["id"]
        dict_content = render_dict_yaml(
            accent, chars_by_accent[aid], phrases_by_accent[aid], version
        )
        (out_dir / f"{aid}.dict.yaml").write_text(dict_content, encoding="utf-8", newline="\n")

    # 2. Generate 6 x 4 x 2 = 48 *.schema.yaml files (standard toneless + *_tone variants)
    all_schema_ids: list[str] = []
    schemas_by_accent: dict[str, list[str]] = {a["id"]: [] for a in accents}
    for accent in accents:
        aid = accent["id"]
        for with_tones in (False, True):
            tone_suffix = "_tone" if with_tones else ""
            for fe in frontends:
                sid = f"{aid}{fe['suffix']}{tone_suffix}"
                all_schema_ids.append(sid)
                schemas_by_accent[aid].append(sid)
                schema_content = render_schema_yaml(accent, fe, version, with_tones=with_tones)
                (out_dir / f"{sid}.schema.yaml").write_text(
                    schema_content, encoding="utf-8", newline="\n"
                )

    # 3. Generate default.custom.yaml for all-in-one usage (primary Peng'im + tone variants)
    primary_ids = [a["id"] for a in accents] + [f"{a['id']}_tone" for a in accents]
    (out_dir / "default.custom.yaml").write_text(
        render_default_custom_yaml(primary_ids, "all accents — Peng'im & tone variants"),
        encoding="utf-8",
        newline="\n",
    )

    # 4. Optionally package clean flat release ZIPs (all-in-one + per-accent)
    zips_created = 0
    if release_dir is not None:
        if release_dir.exists():
            shutil.rmtree(release_dir)
        release_dir.mkdir(parents=True, exist_ok=True)
        license_path = REPO_ROOT / "LICENSE"
        checksums: list[str] = []

        # All-in-one bundle
        all_zip_name = f"pengim-ime-{version}-all.zip"
        all_zip_path = release_dir / all_zip_name
        with zipfile.ZipFile(all_zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for yaml_file in sorted(out_dir.glob("*.yaml")):
                zf.write(yaml_file, arcname=yaml_file.name)
            zf.writestr(
                "INSTALL.txt",
                render_install_txt("all accents", version, all_schema_ids),
            )
            if license_path.exists():
                zf.write(license_path, arcname="LICENSE")
        checksums.append(f"{sha256_file(all_zip_path)}  {all_zip_name}")
        zips_created += 1

        # Per-accent bundles (super convenient for non-GitHub & mobile Hamster/Fcitx5 users)
        for accent in accents:
            aid = accent["id"]
            zip_name = f"pengim-ime-{version}-{aid}.zip"
            zip_path = release_dir / zip_name
            accent_schemas = schemas_by_accent[aid]
            with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                zf.write(out_dir / f"{aid}.dict.yaml", arcname=f"{aid}.dict.yaml")
                for sid in accent_schemas:
                    zf.write(
                        out_dir / f"{sid}.schema.yaml",
                        arcname=f"{sid}.schema.yaml",
                    )
                zf.writestr(
                    "default.custom.yaml",
                    render_default_custom_yaml(
                        accent_schemas, f"{accent['zh_name']} / {accent['en_name']}"
                    ),
                )
                zf.writestr(
                    "INSTALL.txt",
                    render_install_txt(
                        f"{accent['zh_name']} ({accent['en_name']})",
                        version,
                        accent_schemas,
                    ),
                )
                if license_path.exists():
                    zf.write(license_path, arcname="LICENSE")
            checksums.append(f"{sha256_file(zip_path)}  {zip_name}")
            zips_created += 1

        (release_dir / "SHA256SUMS.txt").write_text(
            "\n".join(checksums) + "\n", encoding="utf-8", newline="\n"
        )

    return {
        "dicts": len(accents),
        "schemas": len(all_schema_ids),
        "zips": zips_created,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--version",
        default=None,
        help="Version string embedded in YAML headers and ZIP filenames (default: UTC YYYY.MM.DD)",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=REPO_ROOT / "dist" / "rime",
        help="Output directory for generated Rime *.yaml files",
    )
    parser.add_argument(
        "--release",
        action="store_true",
        help="Also package flat release ZIP bundles into dist/releases/",
    )
    parser.add_argument(
        "--release-dir",
        type=Path,
        default=REPO_ROOT / "dist" / "releases",
        help="Output directory for release ZIP bundles (used with --release)",
    )
    args = parser.parse_args()

    stats = build_all(
        out_dir=args.out_dir,
        release_dir=args.release_dir if args.release else None,
        version=args.version,
    )
    print(
        f"Build complete: {stats['dicts']} dicts, {stats['schemas']} schemas -> {args.out_dir}"
        + (f"; {stats['zips']} release ZIPs -> {args.release_dir}" if args.release else "")
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
