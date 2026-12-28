# Canonical Lexicon & Schema Specification

[中文](SCHEMA.md) | **English**

This document is the authoritative specification for `pengim-ime`'s canonical data files (`data/characters.tsv`, `data/phrases.tsv`) and configuration files (`config/accents.json`, `config/frontends.json`).

---

## 1. Design Principles

1. **Single source of truth:** Never hand-edit generated Rime `*.dict.yaml` or `*.schema.yaml` files. All 6 regional accents and 4 romanization frontends are compiled deterministically from `data/*.tsv` and `config/*.json`.
2. **Engine-agnostic data:** Keeping the lexicon in clean, normalized TSV makes it easy to review in Git, edit in spreadsheets, validate in CI, and export to other targets (SQLite, JSON, web tools, or future IMEs) beyond Rime.
3. **One reading per row:** Each row represents one `(text, pengim)` pair together with the set of accents where that reading applies and optional linguistic metadata.

---

## 2. File Format Conventions

Both `data/characters.tsv` and `data/phrases.tsv` must follow these formatting rules (enforced by `scripts/validate.py`):

- **Encoding:** UTF-8 **without BOM**
- **Line endings:** LF (`\n`), with a trailing newline at EOF
- **Delimiter:** Single tab (`\t`), exactly **7 columns** per row (no raw tabs or newlines inside cells)
- **Sort order:** Sorted lexicographically by `(char/phrase, pengim)` — run `python3 scripts/validate.py --fix` to sort and normalize automatically.
- **Headword script:** **Traditional Chinese** (following OpenCC conventions, matching `kahaani/dieghv`). Rime's built-in `simplifier` converts Traditional to Simplified automatically when the user toggles Simplified mode.

---

## 3. Column Reference

### `data/characters.tsv`
Header: `char	pengim	accents	layer	weight	source	note`

### `data/phrases.tsv`
Header: `phrase	pengim	accents	layer	weight	source	note`

| Column | Required | Format & Semantics | Examples |
| :--- | :---: | :--- | :--- |
| `char` / `phrase` | Yes | `characters.tsv`: exactly 1 Unicode character (including CJK Extension B–G like `𨑨`). `phrases.tsv`: 2 or more characters. No whitespace. | `潮`, `囥`, `食飯`, `𨑨迌` |
| `pengim` | Yes | Canonical **潮語拼音 (`dieghv` root)** spelling with tone digit `1–8` on every syllable. Space-separated for phrases (`len(syllables) == len(phrase)`, unless tagged with layer `F` for contraction). | `die5`, `kng3`, `ziah8 bung7` |
| `accents` | Yes | Which regional accent(s) use this reading. Supports `all`, comma-separated accent IDs, or `all,-<accent>` exclusion syntax. No spaces. | `all`, `dieziu,tenghai`, `all,-dioion` |
| `layer` | No | Optional comma-separated linguistic/etymological tag(s) from the table below (canonical order `L,C,B,S,J,H,F,T`). Rendered in Rime candidate comments when present. Leave empty if unverified. | `C`, `L`, `C,B`, `C,J` |
| `weight` | No | Optional Rime frequency weight: non-negative integer (`200`) or percentage (`50%`). **Leave empty for ordinary characters** (see §6). | *(empty)*, `200`, `50%` |
| `source` | No | Short provenance tag indicating where the entry came from. | `dieghv`, `dieghv-ext`, `community`, `xinchaoshan1997` |
| `note` | No | Free-text gloss, example usage, dialect nuance, or full bibliographic citation. | `白讀（分物）`, `李新魁、林倫倫 1992 p.69` |

---

## 4. Accent IDs & Compact Expression Syntax

The 6 canonical accents (defined in `config/accents.json`) are always ordered as:

| Accent ID | Chinese | Traditional Teochew Name |
| :--- | :--- | :--- |
| `dieziu` | 潮州 | Teochew |
| `suantau` | 汕頭 | Swatow |
| `tenghai` | 澄海 | Tenghai |
| `riaupeng` | 饒平 | Jaopeng |
| `gekion` | 揭陽 | Kityang |
| `dioion` | 潮陽 | Teoyeo |

**Canonical compact notation** (auto-normalized by `scripts/validate.py --fix`):
- **All 6 accents:** `all`
- **5 of 6 accents:** `all,-<missing>` (e.g., `all,-dioion` for `語 ghv2` because only Teoyeo uses `ghu2`)
- **1 to 4 accents:** comma-separated list in canonical order (e.g., `dieziu,tenghai` for `潮 die5`; `suantau,riaupeng,gekion,dioion` for `潮 dio5`)

> **Uniqueness rule:** Within a TSV file, the same `(text, pengim, accent)` triple cannot appear twice—even across two rows with overlapping accent expressions (e.g., one row with `all` and another row with `dieziu` for the same `(char, pengim)`).

---

## 5. Layer Codes (`layer` Column)

Layer codes clarify **reading strata** (文白異讀) and **character orthography** (本字/俗字/借字), and are displayed next to candidates in Rime (e.g., `bung⁷【白】`, `da¹ bou¹【臺】`).

| Code | Label | Meaning | Example |
| :---: | :---: | :--- | :--- |
| `L` | 文讀 | Literary / reading pronunciation (讀書音) | `分 hung1`, `貼 tiep4`, `飯 hueng6` |
| `C` | 白讀 | Colloquial / vernacular pronunciation (白話音) | `分 bung1`, `貼 dah4`, `飯 bung7` |
| `B` | 本字 | Etymological / original historical character | `囥 kng3`, `𨑨迌 tik4 to5`, `㩼 zoi7` |
| `S` | 俗字 | Common vernacular / popular written character | `傢俬 ge1 si1` |
| `J` | 借字 | Phonetic-loan / borrowed character (同音假借) | `膠己人 ga1 gi7 nang5` |
| `H` | 訓讀 | Semantic reading (借義不借音) | `多 zoi7`, `那 hia2` |
| `F` | 合音 | Fused syllable / contraction (allows fewer syllables than characters in `phrases.tsv`) | `勿愛 mai3` |
| `T` | 臺語 | Taiwanese / Hokkien-derived written convention | `查埔 da1 bou1`, `查某 da1 bhou2` |

- Leave `layer` **empty** if you are unsure—do not guess! (Baseline entries imported from `kahaani/dieghv` are left empty until verified.)
- Combine multiple tags with commas in canonical order (`L,C,B,S,J,H,F,T`), e.g., `C,B` → renders as `【白本】`.

---

## 6. How `weight` Works with Rime (`use_preset_vocabulary: true`)

Compiled `*.dict.yaml` files set `use_preset_vocabulary: true`, which imports Rime's built-in frequency table (`essay.txt`) so common Chinese characters and standard compounds rank naturally.

- **Leave `weight` empty for standard single characters** so Rime uses `essay.txt`'s natural character frequencies. Putting a flat number like `100` on every character would override `essay.txt` and cause rare characters to tie with common ones.
- **Set `weight` selectively** when you want to:
  - Boost a common Teochew colloquial reading over a rare literary one (e.g., `飯 bung7` or `分 bung1`), or
  - Rank an everyday Teochew phrase (e.g., `食茶`, `呾話`, `做呢`) above single-character combinations, or
  - Demote an archaic/rare reading with a percentage (e.g., `10%`).

---

## 7. Canonical Internal Phonology (`pengim` Column)

`data/*.tsv` uses **`dieghv`'s ASCII 潮語拼音** with mandatory tone numbers `1–8` as the canonical internal encoding because it is lossless, ASCII-only, and directly compiles to all 4 frontends:

- **Initials (18):** *(zero)*, `b`, `bh`, `c`, `d`, `g`, `gh`, `h`, `k`, `l`, `m`, `n`, `ng`, `p`, `r`, `s`, `t`, `z`
- **Vowels:** `a`, `e` ([e]), `i`, `o`, `u`, `v` ([ɯ] / [ɤ])
- **Syllabic nasals:** `m`, `mh`, `ng`, `ngh` (with optional initial consonant for `ng`/`ngh`, e.g., `mng5`, `hng5`, `tng1`, `hngh4`)
- **Codas:**
  - Open or nasalized vowels: `-n` (nasalization, e.g., `dan3`, `sian1`)
  - Nasal stops: `-m`, `-ng`
  - Checked stops (入聲): `-p`, `-k`, `-h`
- **Checked-tone invariant (enforced by validator):**
  - Tones **`4` and `8`** MUST end in `-p`, `-k`, or `-h`.
  - Tones **`1, 2, 3, 5, 6, 7`** MUST NOT end in `-p`, `-k`, or `-h`.

### How Canonical `pengim` Maps to the 4 Frontends (`config/frontends.json`)

| Sound / Example | `pengim` (`<accent>`) | `gd60` (`<accent>_60`) | `mtr` (`<accent>_mtr`) | `ggn` (`<accent>_ggn`) |
| :--- | :--- | :--- | :--- | :--- |
| Stops (`不/普/無`) | `b / p / bh` | `b / p / bh` | `p / ph / b` | `b / p / bh` |
| Affricates / `/dz/` (`食/草/日`) | `z / c / r` | `z / c / r` | `ts / tsh / j` | `j / ch / y` |
| Vowel `/ɯ/` (`語`, `汝`, `去`) | `v` (`ghv`, `lv`, `kv`) | `e` (`ghe`, `le`, `ke`) | `ur` (shortcut `v`) | `eu` (shortcut `v`) |
| Vowel `/e/` (`茶`, `青`) | `e` (`de`, `cen`) | `ee` / `v` (`dee`, `ceen`) | `e` (`te`, `tshen`) | `e` (`de`, `chen`) |
| `au` vs `ao` (`草`, `好`) | `au` (fuzzy `ao`) | `ao` | `au` | `ao` |
| Syllabic `ng` (`園`, `門`) | `ng` (`hng`, `mng`) | `en` (`hen`, `men`) | `ng` (`hng`, `mng`) | `en` (`hen`, `men`) |
| Checked codas (`十`, `北`, `食`) | `-p / -k / -h` | `-b / -g / -h` | `-p / -k / -h` | `-p / -k / -h` |
| Nasalization (`呾`, `鼻`) | `-n` (displays `ⁿ`, optional) | `-n` (optional) | `-n` (displays `ⁿ`, optional) | `-n` (displays `ⁿ`, optional) |

---

## 8. Sample Entries

**`data/characters.tsv`**
```tsv
char	pengim	accents	layer	weight	source	note
分	bung1	all	C		community	白讀（分物）
分	hung1	all	L		dieghv	
囥	kng3	all	C,B		community	藏、收起
潮	die5	dieziu,tenghai			dieghv	
潮	dio5	suantau,riaupeng,gekion,dioion			dieghv	
語	ghu2	dioion			dieghv	
語	ghv2	all,-dioion			dieghv	
```

**`data/phrases.tsv`**
```tsv
phrase	pengim	accents	layer	weight	source	note
食茶	ziah8 de5	all	C	200	community	喝茶
食飯	ziah8 bung7	all	C	200	community	吃飯
潮州	die5 ziu1	dieziu,tenghai	C	200	community	
潮州	dio5 ziu1	suantau,riaupeng,gekion,dioion	C	200	community	
𨑨迌	tik4 to5	all,-gekion	C,B	200	community	玩耍
𨑨迌	tek4 to5	gekion	C,B	200	community	玩耍
```
