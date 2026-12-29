#!/usr/bin/env python3
"""Compile canonical pengim-ime data/*.tsv + config/*.json into Rime artifacts and release ZIPs."""

from __future__ import annotations

import argparse
import hashlib
import re
import shutil
import stat
import struct
import sys
import zipfile
from datetime import datetime, timedelta, timezone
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


# Legacy MS-DOS ZIP headers carry no timezone, so naive extractors (notably
# Windows File Explorer and PowerShell Expand-Archive) interpret them as local
# time. Shifting the DOS timestamp back by 14 hours guarantees extracted files
# stay in the past even in UTC-12 (with 2 hours of headroom for DST and client
# clock skew), avoiding Rime/Weasel's infinite maintenance loop on future mtimes.
ZIP_DOS_UTC_OFFSET = timedelta(hours=14)
# Small safety margin on the UTC Info-ZIP Extended Timestamp (0x5455) field to
# absorb minor client clock skew on extractors that honor UTC timestamps (macOS
# Archive Utility/ditto, Linux unzip, 7-Zip).
ZIP_UT_CLOCK_SKEW_BUFFER = timedelta(minutes=5)
ZIP_EXTENDED_TIMESTAMP_ID = 0x5455


def make_zip_info(arcname: str, build_time: datetime) -> zipfile.ZipInfo:
    """Create a ZipInfo with UTC-12-safe DOS and Info-ZIP 0x5455 UTC timestamps."""
    utc_time = (
        build_time.replace(tzinfo=timezone.utc)
        if build_time.tzinfo is None
        else build_time.astimezone(timezone.utc)
    )
    dos_dt = utc_time - ZIP_DOS_UTC_OFFSET
    # MS-DOS timestamps have 2-second granularity (even seconds only).
    dos_tuple = (
        dos_dt.year,
        dos_dt.month,
        dos_dt.day,
        dos_dt.hour,
        dos_dt.minute,
        dos_dt.second & ~1,
    )
    info = zipfile.ZipInfo(filename=arcname, date_time=dos_tuple)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.create_system = 3  # Unix, so POSIX mode bits in external_attr apply
    info.external_attr = (stat.S_IFREG | 0o644) << 16
    unix_ts = int((utc_time - ZIP_UT_CLOCK_SKEW_BUFFER).timestamp())
    # Info-ZIP Extended Timestamp (0x5455): header ID, payload size (5),
    # flags=0x01 (mtime in both local & central headers), uint32 UTC mtime.
    info.extra = struct.pack("<HHBI", ZIP_EXTENDED_TIMESTAMP_ID, 5, 1, unix_ts)
    return info


def _write_zip_entry(
    zf: zipfile.ZipFile, arcname: str, data: bytes | str, build_time: datetime
) -> None:
    payload = data.encode("utf-8") if isinstance(data, str) else data
    zf.writestr(make_zip_info(arcname, build_time), payload)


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
    build_time: datetime | None = None,
) -> dict[str, int]:
    errors, _ = validate_dataset(data_dir=data_dir, config_dir=config_dir)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        raise RuntimeError(f"Refusing to build: {len(errors)} validation error(s).")

    if build_time is None:
        build_utc = datetime.now(timezone.utc)
    elif build_time.tzinfo is None:
        build_utc = build_time.replace(tzinfo=timezone.utc)
    else:
        build_utc = build_time.astimezone(timezone.utc)

    if not version:
        version = build_utc.strftime("%Y.%m.%d")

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
        license_bytes = license_path.read_bytes() if license_path.exists() else None
        checksums: list[str] = []

        # All-in-one bundle
        all_zip_name = f"pengim-ime-{version}-all.zip"
        all_zip_path = release_dir / all_zip_name
        with zipfile.ZipFile(all_zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for yaml_file in sorted(out_dir.glob("*.yaml")):
                _write_zip_entry(zf, yaml_file.name, yaml_file.read_bytes(), build_utc)
            _write_zip_entry(
                zf,
                "INSTALL.txt",
                render_install_txt("all accents", version, all_schema_ids),
                build_utc,
            )
            if license_bytes is not None:
                _write_zip_entry(zf, "LICENSE", license_bytes, build_utc)
        checksums.append(f"{sha256_file(all_zip_path)}  {all_zip_name}")
        zips_created += 1

        # Per-accent bundles (super convenient for non-GitHub & mobile Hamster/Fcitx5 users)
        for accent in accents:
            aid = accent["id"]
            zip_name = f"pengim-ime-{version}-{aid}.zip"
            zip_path = release_dir / zip_name
            accent_schemas = schemas_by_accent[aid]
            with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                dict_file = out_dir / f"{aid}.dict.yaml"
                _write_zip_entry(zf, dict_file.name, dict_file.read_bytes(), build_utc)
                for sid in accent_schemas:
                    schema_file = out_dir / f"{sid}.schema.yaml"
                    _write_zip_entry(zf, schema_file.name, schema_file.read_bytes(), build_utc)
                _write_zip_entry(
                    zf,
                    "default.custom.yaml",
                    render_default_custom_yaml(
                        accent_schemas, f"{accent['zh_name']} / {accent['en_name']}"
                    ),
                    build_utc,
                )
                _write_zip_entry(
                    zf,
                    "INSTALL.txt",
                    render_install_txt(
                        f"{accent['zh_name']} ({accent['en_name']})",
                        version,
                        accent_schemas,
                    ),
                    build_utc,
                )
                if license_bytes is not None:
                    _write_zip_entry(zf, "LICENSE", license_bytes, build_utc)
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
