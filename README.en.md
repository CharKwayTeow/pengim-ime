# pengim-ime (潮拼輸入法)

[![DOI](https://zenodo.org/badge/github/1515605067.svg)](https://doi.org/10.5281/zenodo.25778430)

[中文](README.md) | **English** | **[Live Typing Sandbox & Lexicon Explorer](https://charkwayteow.github.io/pengim-ime/en/)** · [繁體中文網站](https://charkwayteow.github.io/pengim-ime/) · [简体中文网站](https://charkwayteow.github.io/pengim-ime/zh-hans/)

An open-source, multi-accent **Teochew Peng'im (潮州話拼音)** input method (IME), unified lexicon, and Rime schema generator covering **6 regional Chaoshan accents** and **4 romanization frontends** across Windows, macOS, Linux, Android, and iOS — plus a zero-install **[live browser typing sandbox and 6-accent lexicon explorer](https://charkwayteow.github.io/pengim-ime/en/)**.

> **Lineage & GPL-3.0 Notice:** `pengim-ime` is an actively maintained, independent continuation forked from [kahaani/dieghv](https://github.com/kahaani/dieghv) (by Tenda Huang / 騰達, last updated in 2019), preserving its full Git history and **GPL-3.0** license. Major changes since upstream `dieghv` include migrating the 6 duplicated `*.dict.yaml` files into a single canonical TSV dataset ([Issue #9](https://github.com/kahaani/dieghv/issues/9)), automated validation & Rime schema/dictionary compilation, ready-to-install Release ZIP packages, support for Gaginang Peng'im (`*_ggn`), etymological/reading layer annotations, and fixing the 1960 Peng'im `êng` → `êen` comment bug ([Issue #13](https://github.com/kahaani/dieghv/issues/13)).

---

## Features

- **6 Regional Teochew Accents** generated from one unified source of truth:
  - 潮州 Teochew (`dieziu`) · 汕頭 Swatow (`suantau`) · 澄海 Tenghai (`tenghai`) · 饒平 Jaopeng (`riaupeng`) · 揭陽 Kityang (`gekion`) · 潮陽 Teoyeo (`dioion`)
- **4 Romanization Frontends × 2 Tone Modes (48 Rime schemas total):**
  - **潮語拼音** (`<accent>` / `<accent>_tone`) — `dieghv` Peng'im (default)
  - **省教潮拼** (`<accent>_60` / `<accent>_60_tone`) — 1960 Guangdong Provincial Education Dept. Peng'im
  - **潮語羅馬字** (`<accent>_mtr` / `<accent>_mtr_tone`) — Modern Teochew Romanization (MTR)
  - **家己人潮拼** (`<accent>_ggn` / `<accent>_ggn_tone`) — Gaginang Peng'im
  - **Standard & Tone-Enabled Variants:** Standard schemas are toneless so keys `1–9` always select candidates; `*_tone` schemas allow optional tone digits `1–8` (e.g. `die5`, `ziah8`) and can be switched anytime via `F4`.
- **Traditional & Simplified Chinese** switching built in (OpenCC) + Mandarin Pinyin reverse lookup (`` ` `` prefix).
- **Engine-Agnostic Canonical Lexicon:** Characters and Teochew phrases live in clean, human-editable TSV files (`data/characters.tsv`, `data/phrases.tsv`), validated in CI and compiled automatically to Rime files and flat ZIP bundles.
- **Zero-Dependency Local Toolchain:** Build, validate, search, preview across frontends, compare accents, diff, and test using only Python 3's standard library.

---

## Lexicon Metrics

<!-- METRICS:START -->
- **Total unique characters:** **13,284** (21,579 canonical rows; 13,281 covered across all 6 accents)
- **Total unique Teochew phrases:** **2,803** (4,039 canonical rows; 2,797 covered across all 6 accents)
- **Rime schemas generated:** **6** accents × **4** frontends × **2** tone modes (toneless / with tones) = **48** schemas

| Accent | ID | Unique Chars | Char Readings | Unique Phrases | Phrase Readings |
| :--- | :--- | ---: | ---: | ---: | ---: |
| Teochew (潮州) | `dieziu` | 13,283 | 16,644 | 2,803 | 2,849 |
| Swatow (汕頭) | `suantau` | 13,283 | 16,672 | 2,802 | 2,848 |
| Tenghai (澄海) | `tenghai` | 13,281 | 16,607 | 2,797 | 2,843 |
| Jaopeng (饒平) | `riaupeng` | 13,281 | 16,624 | 2,797 | 2,843 |
| Kityang (揭陽) | `gekion` | 13,282 | 16,617 | 2,797 | 2,843 |
| Teoyeo (潮陽) | `dioion` | 13,282 | 16,613 | 2,797 | 2,843 |
<!-- METRICS:END -->

See **[docs/METRICS.md](docs/METRICS.md)** for source and layer breakdowns (machine-readable JSON: [docs/metrics.json](docs/metrics.json)).

---

## Installation (End Users)

1. Download the ZIP for your accent (or `-all.zip` for all 6 accents) from **[GitHub Releases](https://github.com/CharKwayTeow/pengim-ime/releases)**.
2. Follow the step-by-step instructions for your OS in **[docs/INSTALL.en.md](docs/INSTALL.en.md)**:
   - **Windows:** Weasel (小狼毫)
   - **macOS:** Squirrel (鼠鬚管) or Fcitx5-macOS
   - **Linux:** Fcitx5-Rime or IBus-Rime
   - **Android:** Fcitx5-Android + Rime plugin (recommended) or Trime (同文)
   - **iOS:** Hamster (仓输入法) or 元书输入法 (direct ZIP import)

---

## Repository Layout

```text
├── config/
│   ├── accents.json            # 6 regional accent definitions & fuzzy coda mergers
│   └── frontends.json          # 4 romanization frontends (algebra, preedit, comments)
├── data/
│   ├── characters.tsv          # Canonical single-character Teochew lexicon
│   └── phrases.tsv             # Canonical multi-character Teochew phrase lexicon
├── docs/
│   ├── SCHEMA.md / SCHEMA.en.md   # Complete data format, phonology & layer-tag reference
│   ├── INSTALL.md / INSTALL.en.md # Multi-platform Rime installation guide
│   └── METRICS.md / metrics.json  # Auto-generated lexicon coverage metrics
├── reference/
│   └── dieghv_dictionary.tsv   # Original 1983 《潮州音字典》 source table from dieghv
├── scripts/
│   ├── common.py               # Shared parsers, accent expansion & phonology rules
│   ├── validate.py             # Strict TSV/config validator (with --fix auto-formatter)
│   ├── build.py                # Compiles dist/rime/*.yaml (standard + tone) & release ZIPs
│   ├── stats.py                # Computes lexicon metrics & updates README/METRICS.md
│   ├── lookup.py               # CLI search, 4-frontend preview, accent compare & semantic diff
│   ├── import_lexicon.py       # GPL-3.0-compatible lexicon importer with 6-accent adaptation
│   ├── migrate_dieghv.py       # Reproducible migration script from upstream dieghv
│   └── tests/                  # Modular unit & integration tests (7 test modules)
├── CONTRIBUTING.md / CONTRIBUTING.en.md
└── LICENSE                     # GNU General Public License v3.0
```

---

## Quick Start for Developers & Contributors

Requires **Python 3.10+** (no `pip install` required):

```bash
# 1. Validate canonical TSVs and JSON configs (use --fix to auto-sort/normalize)
python3 scripts/validate.py

# 2. Run unit and integration tests
python3 -m unittest discover -s scripts/tests -v

# 3. Build Rime dictionaries & 48 schemas (standard + *_tone) into dist/rime/
python3 scripts/build.py

# 4. Also package flat per-accent and all-in-one release ZIPs into dist/releases/
python3 scripts/build.py --release --version v0.1.0-local

# 5. Refresh lexicon metrics in README and docs/METRICS.md
python3 scripts/stats.py --update

# 6. Search lexicon, preview all 4 frontends, compare accents, or view semantic diffs
python3 scripts/lookup.py search 骹 --preview
python3 scripts/lookup.py preview "ziah8 bung7" --layer C,B --all-accents
python3 scripts/lookup.py compare dieziu dioion --limit 20
python3 scripts/lookup.py diff --git origin/main
```

Want to add missing characters, colloquial readings, or Teochew phrases? See **[CONTRIBUTING.en.md](CONTRIBUTING.en.md)** and **[docs/SCHEMA.en.md](docs/SCHEMA.en.md)**.

---

## Comparison with Other Teochew Rime Projects

| Feature | **pengim-ime** (this project) | **[kahaani/dieghv](https://github.com/kahaani/dieghv)** | **[LPC / Teochew-Rime](https://github.com/Language-Preservation-Community/Teochew-Rime)** | **[OpenTeochew / rime-teochew](https://github.com/OpenTeochew/rime-teochew)** |
| :--- | :--- | :--- | :--- | :--- |
| **License** | GPL-3.0 | GPL-3.0 | GPL-3.0 | Apache-2.0 |
| **Regional Accents** | **6 accents** compiled from 1 canonical TSV (`dieziu`, `suantau`, `tenghai`, `riaupeng`, `gekion`, `dioion`) | 6 accents in 6 separate `.dict.yaml` files (original foundation) | 6 `dieghv` accent files + unified `teochew` dict | Unified Teochew dictionary |
| **Romanization Systems** | **4 frontends**: `dieghv`, 1960 GD Peng'im, MTR, Gaginang (`*_ggn`) | 3 frontends: `dieghv`, 1960 GD, MTR | `dieghv`, 1960 GD, MTR, plus pioneered Gaginang (`teochew_ggn`) | **PUJ (Pe̍h-ūe-jī)** + **DP (Peng'im)**, with mixed Hanzi/romanization output |
| **Tone Input** | Toneless default + optional **`*_tone`** schemas (`1–8`) | Toneless | Toneless | Tone numbers with auto-diacritics (via Lua filters) |
| **Reverse Lookup** | Mandarin Pinyin (`` ` ``) | Mandarin Pinyin | Mandarin Pinyin | **Mandarin + English** reverse lookup |
| **Packaging & Web Tools** | Prebuilt flat per-accent Release ZIPs + **live browser sandbox & 6-accent lexicon comparator** | Manual repo install + *Gatian* tutorial | Manual repo install | Build/release scripts + Lua filters |
| **Best fit when you want…** | All 6 Chaoshan accents, 4 Peng'im variants (incl. Gaginang), optional tones, and zero-setup browser tryout | The original reference repo and *Gatian* Peng'im tutorial | Original Gaginang community curation | **PUJ (Pe̍h-ūe-jī)**, mixed romanization typing, or **English reverse lookup** |

---

## Frequently Asked Questions (FAQ)

- **How do I type Teochew on Windows, macOS, Linux, Android, or iOS?**
  Install a Rime client for your OS — Weasel (Windows), Squirrel or Fcitx5-macOS (macOS), Fcitx5-Rime or IBus-Rime (Linux), Fcitx5-Android with the Rime plugin or Trime (Android), or Hamster / 元書輸入法 (iOS) — then download a ready-to-install `pengim-ime-*.zip` from [GitHub Releases](https://github.com/CharKwayTeow/pengim-ime/releases), extract (or import on iOS), and Redeploy. You can also test all 6 accents and 4 romanizations immediately in the [live browser sandbox](https://charkwayteow.github.io/pengim-ime/en/).
- **Which of the 6 Chaoshan accents should I choose?**
  Pick the variety closest to how you speak: Teochew (`dieziu`, prefectural standard preserving `-m/-p` with modern fuzzy `-ng/-k`), Swatow (`suantau`, urban coastal variety), Tenghai (`tenghai`, velarized `-ng/-k/-h` codas and `潮 die5`), Jaopeng (`riaupeng`, northeastern variety with `潮 dio5`), Kityang (`gekion`, Rongcheng variety with `-m/-p` and `𨑨 tek4`), or Teoyeo (`dioion`, Lianjiang variety with `-u` for `/ɯ/` such as `語 ghu2` and `事 su7`). If unsure, start with `dieziu` or `suantau`, or download `-all.zip` and switch anytime via `F4`.
- **Which romanization frontend should I use (`dieghv`, 1960 GD, MTR, or Gaginang)?**
  All 4 frontends share the same 6-accent lexicon: **潮語拼音 (`dieghv`, default)** for everyday ASCII typing (`v` for `/ɯ/`, `-p/-k/-h`); **省教潮拼 (`*_60`)** for the 1960 Guangdong Provincial Education Department scheme (`e/ê`, `-b/-g/-h`, `ao`); **潮語羅馬字 (`*_mtr`)** for POJ/Hokkien-like stops (`p/ph/b`, `ts/tsh/j`, `ur`); or **家己人潮拼 (`*_ggn`)** for Gaginang / WhatTCSay spelling (`j/ch/y`, `eu`, `ao`).
- **Do I have to type tones, and does it support Simplified Chinese?**
  No — standard schemas are toneless by default so keys `1–9` select candidates directly. Press `F4` or ``Ctrl+` `` to switch to any `*_tone` schema for optional tone-digit (`1–8`) filtering. Traditional/Simplified switching via OpenCC is built in via `F4`.
- **What if I forget a Teochew reading or find a missing word?**
  Prefix any Mandarin Pinyin query with a backtick (e.g. `` `chao ``) to reverse-lookup its Teochew Peng'im reading and tone. To add missing words or regional readings, open a **Missing Entry** issue on GitHub (no coding required) or submit a PR to `data/characters.tsv` / `data/phrases.tsv`.

---

## License & Acknowledgments

- Licensed under **[GNU General Public License v3.0](LICENSE)**.
- Built on the foundational 6-accent work of [kahaani/dieghv](https://github.com/kahaani/dieghv) (Tenda Huang / 騰達, GPL-3.0) and the [Rime Input Method Engine](https://rime.im/).
- Expanded lexicon entries and annotations incorporate GPL-3.0-compatible open data from:
  - [Language-Preservation-Community/Teochew-Rime](https://github.com/Language-Preservation-Community/Teochew-Rime) (GPL-3.0) — Gaginang Peng'im frontend, layer-tag comment conventions, and curated etymological entries.
  - [hokkien-writing/dataset](https://github.com/hokkien-writing/dataset) (MIT) and [OpenTeochew/rime-teochew](https://github.com/OpenTeochew/rime-teochew) (Apache-2.0) — Teochew clippings and digitized 1841–1888 public-domain Swatow/Teochew dictionaries (filtered to Traditional Chinese headwords and phonologically adapted across all 6 accents).
