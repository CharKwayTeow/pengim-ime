# Contributing to pengim-ime

[中文](CONTRIBUTING.md) | **English**

Contributions of all sizes are welcome—from reporting a single missing colloquial character to adding Teochew phrase lists, fixing accent differences, or improving the build tooling!

Please read **[docs/SCHEMA.en.md](docs/SCHEMA.en.md)** for the full TSV column and phonology reference before editing `data/*.tsv`.

---

## Option 1: Don't Use Git? Open an Issue!

If you are a Teochew speaker who noticed a missing character, colloquial reading, or everyday phrase, you don't need to touch Git or code:

1. Go to **Issues → New Issue**.
2. Choose **Missing character, reading, or Teochew phrase**.
3. Fill in the character/phrase, pronunciation (as close as you know), accent(s), and an example or dictionary reference.

Maintainers will verify the Peng'im spelling/tone and add it to `data/*.tsv`.

---

## Option 2: Submitting a Pull Request

### Prerequisites
- **Python 3.10+** (no third-party packages required—all scripts use the Python standard library!)
- **Git**

### Step-by-step workflow

1. **Fork and clone** the repository, then create a feature branch:
   ```bash
   git checkout -b add-colloquial-readings
   ```

2. **Edit only canonical source files:**
   - Single characters & missing readings → `data/characters.tsv`
   - Multi-character Teochew phrases → `data/phrases.tsv`
   - Accent or romanization rules → `config/accents.json` / `config/frontends.json`
   - *Do not commit generated files in `dist/`* (they are gitignored and built automatically by CI).

3. **Auto-format and validate your changes:**
   ```bash
   python3 scripts/validate.py --fix
   ```
   This sorts rows deterministically by `(text, pengim)`, normalizes `accents` (e.g., `all,-dioion`) and `layer` tag ordering, and checks:
   - UTF-8 without BOM, LF line endings, exact 7-column TSV structure
   - Valid canonical Peng'im syllables and checked-tone (`4`/`8` ↔ `-p/-k/-h`) consistency
   - No duplicate `(text, pengim, accent)` entries across overlapping accent expressions
   - Valid `layer` codes (`L, C, B, S, J, H, F, T`) and `weight` format
   - Phrase syllable count matching character count (unless tagged with `F` for contraction)

4. **Refresh lexicon metrics (when editing `data/*.tsv` or `config/*.json`):**
   ```bash
   python3 scripts/stats.py --update
   ```

5. **Run the test suite:**
   ```bash
   python3 -m unittest discover -s scripts/tests -v
   ```

6. **Build and inspect locally (recommended for schema/lexicon changes):**
   ```bash
   python3 scripts/build.py
   # Preview a reading across all 4 frontends and 6 accents
   python3 scripts/lookup.py preview "ziah8 bung7" --layer C,B --all-accents
   # Review a semantic diff of your changes against main
   python3 scripts/lookup.py diff --git origin/main
   ```
   Copy the generated `dist/rime/*.yaml` files into your Rime user folder, click **Redeploy**, and test typing your new entries.

7. **Commit and open a Pull Request:**
   - Keep commits focused (e.g., separate lexicon additions from script/schema changes).
   - Fill out the PR checklist and mention your reference sources.

---

## Data Quality & Licensing Guidelines

1. **Traditional Chinese headwords:** Always use Traditional Chinese characters in `data/characters.tsv` and `data/phrases.tsv` (matching OpenCC conventions). Simplified Chinese output is handled automatically by Rime's `simplifier`.
2. **Accurate tones & accent scope:**
   - Use canonical `dieghv` Peng'im with tone numbers `1–8` (`docs/SCHEMA.md` §7).
   - If you only know the pronunciation for one accent (e.g., `dieziu` or `suantau`), list only that accent instead of marking `all`—other speakers can extend it later.
3. **Cite your source:** Fill in `source` (e.g., `community`, `xinchaoshan1997`, `linlunlun`) and add a brief gloss or page reference in `note` when helpful.
4. **Leave `weight` empty for standard single characters:** Only add an explicit `weight` when intentionally boosting a colloquial reading/phrase or demoting a rare reading (see `docs/SCHEMA.md` §6).
5. **GPL-3.0 license compatibility (strict):**
   - This repository is licensed under **GPL-3.0**.
   - **Allowed sources:** Original contributor knowledge, public-domain works, **CC0**, **MIT**, **Apache-2.0**, **BSD**, or **GPL-3.0** open datasets (preserving any required attribution notices).
   - **Not allowed:** Bulk-scraping copyrighted websites/dictionaries without permission, or copying datasets licensed under **CC BY-NC** (non-commercial) or **CC BY-ND** (no-derivatives), which are incompatible with GPL-3.0.

---

## Maintainer Guide: Cutting a Release

Release ZIP bundles (all-in-one + 6 per-accent flat ZIPs + `SHA256SUMS.txt`) are built and published automatically by `.github/workflows/release.yml`:

```bash
# Ensure main is clean and CI is green
git checkout main && git pull

# Create and push a version tag
git tag -a v0.1.0 -m "Release v0.1.0"
git push origin v0.1.0
```

You can also trigger a release build manually from **GitHub → Actions → Release → Run workflow**.
