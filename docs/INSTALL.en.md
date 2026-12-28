# Installation Guide

[中文](INSTALL.md) | **English**

`pengim-ime` publishes ready-to-use **flat `.zip` bundles** on **[GitHub Releases](https://github.com/CharKwayTeow/pengim-ime/releases)** so you don't need Git or Python to install it.

## 1. Choose Your Download Bundle

- **Single accent (recommended for most users):** Download `pengim-ime-<version>-<accent>.zip` (`dieziu` 潮州, `suantau` 汕頭, `tenghai` 澄海, `riaupeng` 饒平, `gekion` 揭陽, or `dioion` 潮陽). Contains that accent's dictionary + all 4 spelling frontends in both **standard (toneless)** and **`*_tone` (optional tone-number)** variants (8 schemas) + a ready `default.custom.yaml`.
- **All accents:** Download `pengim-ime-<version>-all.zip` if you want all 6 accents installed together.

> **Important if you already use other Rime schemas** (such as `rime-ice` / 霧凇拼音 or `rime-wanxiang` / 萬象拼音): do **not** overwrite your existing `default.custom.yaml`! Copy only the `*.dict.yaml` and `*.schema.yaml` files, then add the schema IDs you want (e.g., `- schema: dieziu`) into your existing `default.custom.yaml` under `patch: schema_list:`.

---

## 2. Install by Platform

### Windows — Weasel (小狼毫)
1. Install [Weasel (小狼毫)](https://rime.im/download/).
2. Right-click the Weasel tray icon → **用戶資料夾 (User Folder)** (usually `%APPDATA%\Rime`).
3. Extract all `*.yaml` files from the downloaded ZIP into that folder.
4. Right-click the Weasel tray icon → **重新部署 (Redeploy)**.
5. Press `Ctrl + `` ` `` or `F4` to select your Teochew schema.

### macOS — Squirrel (鼠鬚管) or Fcitx5-macOS
**Squirrel (鼠鬚管):**
1. Install [Squirrel](https://rime.im/download/).
2. Open your Rime user folder (`~/Library/Rime`).
3. Extract all `*.yaml` files from the downloaded ZIP into `~/Library/Rime`.
4. Click the input menu bar icon → **部署 (Deploy)** (or run `/Library/Input\ Methods/Squirrel.app/Contents/MacOS/Squirrel --reload`).
5. Press `Ctrl + `` ` `` or `F4` to switch schemas.

**Fcitx5-macOS:**
1. Install [Fcitx5-macOS](https://fcitx-contrib.github.io/) with the **Rime** plugin.
2. Copy the `*.yaml` files into `~/.local/share/fcitx5/rime` and redeploy Rime from the Fcitx5 menu.

### Linux — Fcitx5-Rime or IBus-Rime
1. Install `fcitx5-rime` (recommended) or `ibus-rime` from your distribution's package manager.
2. Extract the `*.yaml` files into:
   - Fcitx5-Rime: `~/.local/share/fcitx5/rime`
   - IBus-Rime: `~/.config/ibus/rime`
3. Trigger **Deploy** from the Fcitx5/IBus menu and select your schema (`F4` or `Ctrl + `` ` ``).

### Android — Fcitx5-Android (Recommended) or Trime (同文)
**Fcitx5-Android + Rime Plugin (recommended — lets you switch English, Mandarin, and Teochew inside one keyboard):**
1. Install [Fcitx5 for Android](https://github.com/fcitx5-android/fcitx5-android) and its **Rime Plugin** (from GitHub Releases or F-Droid).
2. Enable **Rime** inside Fcitx5's Input Methods settings.
3. Open your phone's Files app (DocumentsUI) → select **Fcitx 5 for Android** in the sidebar → navigate to `data/rime/`.
4. Copy the `*.yaml` files from the ZIP into `data/rime/`, then tap **Deploy** in Fcitx5's Rime menu.

**Trime (同文輸入法 3.x):**
1. Install [Trime](https://github.com/osfans/trime) from GitHub Releases or F-Droid.
2. Extract the `*.yaml` files into Trime's Rime folder (typically `/sdcard/rime`), then tap **部署 (Deploy)** in Trime settings.

### iOS — Hamster (仓输入法) or 元书输入法
1. Install **元书输入法** or **仓输入法 (Hamster)** from the App Store and enable it in **Settings → General → Keyboard → Keyboards**.
2. Download the desired `pengim-ime-*.zip` bundle in Safari (saved to the Files app).
3. Open Hamster / 元书 → **Import Schema from ZIP (压缩包导入新方案)** → pick the downloaded ZIP → **重新部署 (Redeploy)**.
4. Select your Teochew schema from the Rime schema switcher.

---

## 3. Tips for Daily Typing

- **Optional tone-number input (`*_tone` schemas):** Standard schemas (e.g., `dieziu`, `dieziu_60`) are toneless so number keys `1–9` always pick candidates immediately. If you want to filter homophones by tone (`1–8`, e.g., `die5`, `ziah8 bung7`), press `Ctrl + `` ` `` or `F4` and switch to the matching `*_tone` schema (e.g., `dieziu_tone`). In `*_tone` schemas, tones are optional; to select a candidate without entering a tone digit, use `Space` (#1), arrow keys, or type `'` followed by a number key.
- **Reverse lookup with Mandarin Pinyin:** Type `` ` `` followed by Mandarin Pinyin (e.g., `` `chao ``) to look up a character's Teochew Peng'im reading.
- **Traditional / Simplified switch:** Press `Ctrl + `` ` `` or `F4` and toggle `漢字 / 汉字`.
- **Shortcuts in `潮語拼音` (`<accent>`):**
  - Type `f` as a shortcut for `ng` (e.g., `fa` → `nga`).
  - Trailing nasal `-n` and glottal stop `-h` can be omitted for faster typing.
  - Initial-letter abbreviations work for multi-character words (e.g., `dz` → `潮州`).
- **Keeping your system keyboard for English on mobile:** Keep Gboard (Android) or Apple English (iOS) as your primary keyboard and switch to Fcitx5 / Hamster via the keyboard-switcher / 🌐 Globe key when typing Teochew.
