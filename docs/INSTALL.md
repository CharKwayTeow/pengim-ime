# 全平台安裝與使用指南

**中文** | [English](INSTALL.en.md)

`pengim-ime` 在 **[GitHub Releases](https://github.com/CharKwayTeow/pengim-ime/releases)** 提供開箱即用的**扁平化 `.zip` 安裝包**，一般用戶無需安裝 Git 或 Python 即可快速上手。

## 1. 選擇下載版本

- **單口音壓縮包（推薦大多數用戶）：** 下載 `pengim-ime-<版本>-<口音>.zip`，例如：
  - `dieziu`（潮州）、`suantau`（汕頭）、`tenghai`（澄海）、`riaupeng`（饒平）、`gekion`（揭陽）、`dioion`（潮陽）
  - 內含該口音詞典、全部 4 種拼寫方案的**標準（免調）版**與 **`*_tone`（帶調）版**（共 8 個方案），以及一份預設的 `default.custom.yaml`。
- **全部六口音合集：** 下載 `pengim-ime-<版本>-all.zip`，一次取得所有口音方案。

> **若您原本已經在使用其他 Rime 方案**（例如「霧凇拼音 `rime-ice`」或「萬象拼音 `rime-wanxiang`」）：**切勿覆蓋**原有的 `default.custom.yaml`！只需複製壓縮包內的 `*.dict.yaml` 與 `*.schema.yaml`，再手動將欲啟用的方案代號（例如 `- schema: dieziu` 或 `- schema: dieziu_tone`）加入您原本的 `default.custom.yaml` 下的 `patch: schema_list:` 即可。

---

## 2. 各系統安裝步驟

### Windows — 小狼毫（Weasel）
1. 下載並安裝 [小狼毫（Weasel）](https://rime.im/download/)。
2. 右鍵點選右下角系統托盤的小狼毫圖標 → **用戶資料夾**（通常位於 `%APPDATA%\Rime`）。
3. 將下載的 ZIP 內所有 `*.yaml` 檔案解壓至該資料夾。
4. 再次右鍵托盤圖標 → **重新部署**。
5. 切換到小狼毫後，按 `Ctrl + `` ` `` 或 `F4` 即可選擇潮拼方案。

### macOS — 鼠鬚管（Squirrel）或 Fcitx5-macOS
**鼠鬚管（Squirrel）：**
1. 下載並安裝 [鼠鬚管（Squirrel）](https://rime.im/download/)。
2. 打開 Rime 用戶目錄：`~/Library/Rime`。
3. 將 ZIP 內所有 `*.yaml` 檔案解壓至 `~/Library/Rime`。
4. 點選頂部選單欄輸入法圖標 → **部署（Deploy）**（或於終端執行 `/Library/Input\ Methods/Squirrel.app/Contents/MacOS/Squirrel --reload`）。
5. 按 `Ctrl + `` ` `` 或 `F4` 切換潮拼方案。

**Fcitx5-macOS：**
1. 安裝 [Fcitx5-macOS](https://fcitx-contrib.github.io/) 並啟用 **Rime** 插件。
2. 將 `*.yaml` 複製至 `~/.local/share/fcitx5/rime`，於選單點選重新部署即可。

### Linux — Fcitx5-Rime 或 IBus-Rime
1. 透過系統套件管理器安裝 `fcitx5-rime`（推薦）或 `ibus-rime`。
2. 將 `*.yaml` 解壓至對應資料夾：
   - Fcitx5-Rime：`~/.local/share/fcitx5/rime`
   - IBus-Rime：`~/.config/ibus/rime`
3. 觸發「重新部署」後按 `F4` 或 `Ctrl + `` ` `` 切換方案。

### Android — 小企鵝輸入法（Fcitx5-Android，推薦）或同文輸入法（Trime）
**Fcitx5-Android + Rime 插件（推薦：可在同一個鍵盤內一鍵切換英文、普通話與潮汕話）：**
1. 安裝 [Fcitx5 for Android](https://github.com/fcitx5-android/fcitx5-android) 及其 **Rime 插件**（可由 GitHub Releases 或 F-Droid 取得）。
2. 在 Fcitx5 設定的「輸入法」中啟用 **Rime**。
3. 開啟手機內建「檔案」App（DocumentsUI）→ 左側選單選擇 **Fcitx 5 for Android** → 進入 `data/rime/` 目錄。
4. 將 ZIP 內所有 `*.yaml` 檔案複製進 `data/rime/`，回到 Fcitx5 的 Rime 選單點選 **部署**。

**同文輸入法（Trime 3.x）：**
1. 由 [Trime GitHub Releases](https://github.com/osfans/trime) 或 F-Droid 安裝同文輸入法。
2. 將 `*.yaml` 解壓到同文的 Rime 目錄（通常為 `/sdcard/rime`），在設定中點選 **部署**。

### iOS — 元書輸入法（推薦）或倉輸入法（Hamster）
1. 至 App Store 安裝 **元書輸入法** 或 **倉輸入法（Hamster）**，並於 **設定 → 一般 → 鍵盤 → 鍵盤** 中啟用。
2. 在 Safari 下載對應口音的 `pengim-ime-*.zip`（會存於「檔案」App 中）。
3. 開啟元書／倉輸入法 → 選擇 **壓縮包導入新方案** → 選取剛下載的 ZIP → 點選 **重新部署**。
4. 即可在輸入法方案列表中切換使用潮拼方案。

---

## 3. 日常打字小技巧

- **選填數字聲調輸入（`*_tone` 帶調方案）：** 標準方案（如 `dieziu`、`dieziu_60`）預設免輸聲調，數字鍵 `1–9` 永遠用於選字；若想以聲調精準篩選同音字（如打 `die5`、`ziah8 bung7`），按 `Ctrl + `` ` `` 或 `F4` 切換至對應的 `*_tone`（帶調）方案即可。在帶調方案中聲調仍可省略；不輸聲調時可用空白鍵選第一項、方向鍵選字，或先按 `'` 再按數字鍵選字。
- **普通話拼音反查潮州音：** 按 `` ` `` 鍵後輸入普通話拼音（如 `` `chao ``），候選詞旁會顯示對應的潮拼讀音與聲調。
- **繁簡切換：** 按 `Ctrl + `` ` `` 或 `F4`，切換 `漢字／汉字`。
- **常用簡拼與快捷輸入（以潮語拼音為例）：**
  - 可用 `f` 鍵代替聲母／韻尾 `ng`（如輸入 `fa` 等同 `nga`）。
  - 音節尾的鼻化 `-n` 與喉塞 `-h` 皆可省略（如 `食飯` 可直接打 `zia bung`）。
  - 支援首字母簡拼（如 `dz` → `潮州`、`ziah bung` 可簡拼 `zb`）。
- **手機端兼顧英文系統鍵盤：** 若平常英文仍習慣使用系統鍵盤（Android Gboard / iOS 蘋果英文鍵盤），建議僅保留系統英文鍵盤 + Fcitx5／元書輸入法，點一下切換鍵／🌐 地球鍵即可直接來回切換。
