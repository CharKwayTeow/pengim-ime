# pengim-ime (潮拼輸入法)

[中文](README.md) | **English**

An open-source, multi-accent **Teochew Peng'im (潮州話拼音)** input method lexicon and Rime schema generator covering **6 regional accents** and **4 romanization frontends** across Windows, macOS, Linux, Android, and iOS.

> **Lineage & GPL-3.0 Notice:** `pengim-ime` is an actively maintained, independent continuation forked from [kahaani/dieghv](https://github.com/kahaani/dieghv) (by Tenda Huang / 騰達, last updated in 2019), preserving its full Git history and **GPL-3.0** license. Major changes since upstream `dieghv` include migrating the 6 duplicated `*.dict.yaml` files into a single canonical TSV dataset ([Issue #9](https://github.com/kahaani/dieghv/issues/9)), automated validation & Rime schema/dictionary compilation, ready-to-install Release ZIP packages, support for Gaginang Peng'im (`*_ggn`), etymological/reading layer annotations, and fixing the 1960 Peng'im `êng` → `êen` comment bug ([Issue #13](https://github.com/kahaani/dieghv/issues/13)).

---

## Features

- **6 Regional Teochew Accents** generated from one unified source of truth:
  - 潮州 Teochew (`dieziu`) · 汕頭 Swatow (`suantau`) · 澄海 Tenghai (`tenghai`) · 饒平 Jaopeng (`riaupeng`) · 揭陽 Kityang (`gekion`) · 潮陽 Teoyeo (`dioion`)
- **4 Romanization Frontends** per accent (24 Rime schemas total):
  - **潮語拼音** (`<accent>`) — `dieghv` Peng'im (default)
  - **省教潮拼** (`<accent>_60`) — 1960 Guangdong Provincial Education Dept. Peng'im
  - **潮語羅馬字** (`<accent>_mtr`) — Modern Teochew Romanization (MTR)
  - **家己人潮拼** (`<accent>_ggn`) — Gaginang Peng'im
- **Traditional & Simplified Chinese** switching built in (OpenCC) + Mandarin Pinyin reverse lookup (`` ` `` prefix).
- **Engine-Agnostic Canonical Lexicon:** Characters and Teochew phrases live in clean, human-editable TSV files (`data/characters.tsv`, `data/phrases.tsv`), validated in CI and compiled automatically to Rime files and flat ZIP bundles.
- **Zero-Dependency Local Toolchain:** Build, validate, and test using only Python 3's standard library.

---

## Lexicon Metrics

<!-- METRICS:START -->
- **Total unique characters:** **7,496** (11,527 canonical rows; 7,492 covered across all 6 accents)
- **Total unique Teochew phrases:** **162** (245 canonical rows; 157 covered across all 6 accents)
- **Rime schemas generated:** **6** accents × **4** frontends = **24** schemas

| Accent | ID | Unique Chars | Char Readings | Unique Phrases | Phrase Readings |
| :--- | :--- | ---: | ---: | ---: | ---: |
| Teochew (潮州) | `dieziu` | 7,495 | 8,608 | 162 | 166 |
| Swatow (汕頭) | `suantau` | 7,495 | 8,640 | 161 | 165 |
| Tenghai (澄海) | `tenghai` | 7,492 | 8,583 | 157 | 161 |
| Jaopeng (饒平) | `riaupeng` | 7,492 | 8,591 | 157 | 161 |
| Kityang (揭陽) | `gekion` | 7,493 | 8,592 | 157 | 161 |
| Teoyeo (潮陽) | `dioion` | 7,493 | 8,589 | 157 | 161 |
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
│   ├── build.py                # Compiles dist/rime/*.yaml and dist/releases/*.zip
│   ├── stats.py                # Computes lexicon metrics & updates README/METRICS.md
│   ├── migrate_dieghv.py       # Reproducible migration script from upstream dieghv
│   └── tests/                  # Modular unit & integration tests (common / validate / build / migrate / stats)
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

# 3. Build Rime dictionaries & schemas into dist/rime/
python3 scripts/build.py

# 4. Also package flat per-accent and all-in-one release ZIPs into dist/releases/
python3 scripts/build.py --release --version v0.1.0-local

# 5. Refresh lexicon metrics in README and docs/METRICS.md
python3 scripts/stats.py --update
```

Want to add missing characters, colloquial readings, or Teochew phrases? See **[CONTRIBUTING.en.md](CONTRIBUTING.en.md)** and **[docs/SCHEMA.en.md](docs/SCHEMA.en.md)**.

---

## License & Acknowledgments

- Licensed under **[GNU General Public License v3.0](LICENSE)**.
- Built on the foundational work of [kahaani/dieghv](https://github.com/kahaani/dieghv) (Tenda Huang / 騰達) and the [Rime Input Method Engine](https://rime.im/).
- Gaginang Peng'im frontend and candidate layer-tag annotation pattern inspired by [Language-Preservation-Community/Teochew-Rime](https://github.com/Language-Preservation-Community/Teochew-Rime) (GPL-3.0).
