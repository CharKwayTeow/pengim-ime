# 潮拼輸入法（pengim-ime）

**中文** | [English](README.en.md)

一套開源、多口音的 **潮州話拼音（潮拼 / Peng'im）** 統一詞庫與 Rime 輸入方案建置項目，支援 **6 種潮汕口音** 與 **4 種拼音方案**，可在 Windows、macOS、Linux、Android、iOS 全平台使用。

> **傳承與 GPL-3.0 授權聲明：** `pengim-ime` 是基於 [kahaani/dieghv](https://github.com/kahaani/dieghv)（原作者騰達 / Tenda Huang，最後更新於 2019 年）獨立延續並持續維護的分支項目，完整保留原始 Git 提交歷史與 **GPL-3.0** 授權協議。相較於原版 `dieghv`，本項目主要改進包括：將六份人工分別維護的 `*.dict.yaml` 整合為單一規範化 TSV 詞庫（實踐原項目 [Issue #9](https://github.com/kahaani/dieghv/issues/9) 構想）、自動化校驗與建置腳本、自動發布各口音開箱即用 Release ZIP 壓縮包、新增「家己人潮拼（`*_ggn`）」方案、支援候選字文白/來源標記，以及修復省教潮拼 `êng` 顯示為 `êen` 的錯誤（[Issue #13](https://github.com/kahaani/dieghv/issues/13)）。

---

## 項目特色

- **六種潮汕口音，統一詞庫同步維護：**
  - 潮州（`dieziu`）· 汕頭（`suantau`）· 澄海（`tenghai`）· 饒平（`riaupeng`）· 揭陽（`gekion`）· 潮陽（`dioion`）
- **四種拼寫前端 × 雙聲調模式（共 48 個 Rime 輸入方案）：**
  - **潮語拼音**（`<口音>` / `<口音>_tone`）— 沿用 `dieghv` 潮語拼音（預設）
  - **省教潮拼**（`<口音>_60` / `<口音>_60_tone`）— 1960 年廣東省教育部門《潮州話拼音方案》
  - **潮語羅馬字**（`<口音>_mtr` / `<口音>_mtr_tone`）— 現代潮語羅馬字（MTR）
  - **家己人潮拼**（`<口音>_ggn` / `<口音>_ggn_tone`）— 家己人（Gaginang）潮拼方案
  - **標準版與帶調版並行：** 標準版預設免調、`1–9` 固定選字；`*_tone`（帶調）版支援選填數字聲調 `1–8`（如 `die5`、`ziah8`），可按 `F4` 隨時切換。
- **內建繁簡切換與反查：** 透過 OpenCC 支援繁體／簡體即時切換，並支援以 `` ` `` 鍵透過普通話拼音反查潮州音。
- **數據與引擎解耦：** 所有單字與潮語詞彙皆以乾淨易讀的 TSV 檔案維護（`data/characters.tsv`、`data/phrases.tsv`），既可自動編譯為 Rime 方案，未來亦便於匯出至 SQLite、JSON 或其他輸入法引擎。
- **零外部依賴工具鏈：** 僅需 Python 3 標準庫即可在本地校驗、查詢、預覽、對比口音、測試與編譯，無需 `pip install`。

---

## 詞庫收錄統計

<!-- METRICS:START -->
- **收錄不重複單字**：**13,284** 字（統一字表 21,579 條讀音，其中 13,281 字覆蓋全部 6 種口音）
- **收錄不重複潮語詞彙**：**2,803** 詞（統一詞表 4,039 條讀音，其中 2,797 詞覆蓋全部 6 種口音）
- **支援方案**：**6** 種口音 × **4** 種拼寫方案 × **2** 種聲調模式（免調／帶調）＝ **48** 個 Rime 輸入方案

| 口音 | 代號 | 支援單字數 | 單字讀音數 | 支援潮語詞彙數 | 詞彙讀音數 |
| :--- | :--- | ---: | ---: | ---: | ---: |
| 潮州（Teochew） | `dieziu` | 13,283 | 16,644 | 2,803 | 2,849 |
| 汕頭（Swatow） | `suantau` | 13,283 | 16,672 | 2,802 | 2,848 |
| 澄海（Tenghai） | `tenghai` | 13,281 | 16,607 | 2,797 | 2,843 |
| 饒平（Jaopeng） | `riaupeng` | 13,281 | 16,624 | 2,797 | 2,843 |
| 揭陽（Kityang） | `gekion` | 13,282 | 16,617 | 2,797 | 2,843 |
| 潮陽（Teoyeo） | `dioion` | 13,282 | 16,613 | 2,797 | 2,843 |
<!-- METRICS:END -->

更多來源與文白標記統計請見 **[docs/METRICS.md](docs/METRICS.md)**（機器可讀 JSON：[docs/metrics.json](docs/metrics.json)）。

---

## 安裝方式（一般用戶）

無需安裝 Git 或 Python，直接從 **[GitHub Releases](https://github.com/CharKwayTeow/pengim-ime/releases)** 下載壓縮包即可：

1. 依您的口音下載對應的單口音包（例如 `pengim-ime-v0.1.0-dieziu.zip`），或下載六口音合集 `pengim-ime-v0.1.0-all.zip`。
2. 參考 **[安裝指南（docs/INSTALL.md）](docs/INSTALL.md)** 完成部署：
   - **Windows：** 小狼毫（Weasel）
   - **macOS：** 鼠鬚管（Squirrel）或 Fcitx5-macOS
   - **Linux：** Fcitx5-Rime 或 IBus-Rime
   - **Android：** 小企鵝輸入法（Fcitx5-Android + Rime 插件，推薦）或同文輸入法（Trime）
   - **iOS：** 元書輸入法或倉輸入法（Hamster，支援直接匯入 ZIP 壓縮包）

---

## 目錄結構

```text
├── config/
│   ├── accents.json            # 六種口音定義與新派模糊音規則
│   └── frontends.json          # 四種拼寫前端（拼寫運算、預編輯與注釋格式）
├── data/
│   ├── characters.tsv          # 統一單字字表（唯一資料來源）
│   └── phrases.tsv             # 統一潮語詞表（唯一資料來源）
├── docs/
│   ├── SCHEMA.md               # 詞庫欄位、口音語法、文白標記與音系完整規範
│   ├── INSTALL.md              # 全平台安裝與使用指南
│   ├── METRICS.md              # 自動生成的詞庫覆蓋統計報告
│   └── *.en.md                 # 英文版文件
├── reference/
│   └── dieghv_dictionary.tsv   # 原版 dieghv 公開之 1983《潮州音字典》原始數據
├── scripts/
│   ├── common.py               # 共用解析、口音展開與潮拼合法性校驗
│   ├── validate.py             # 嚴格資料校驗器（支援 --fix 自動排序與正規化）
│   ├── build.py                # 編譯 dist/rime/*.yaml（標準＋帶調）與 dist/releases/*.zip
│   ├── stats.py                # 計算詞庫統計指標並自動更新文件
│   ├── lookup.py               # CLI 查字詞、四方案預覽、口音對比與語意 Diff 工具
│   ├── import_lexicon.py       # GPL-3.0 相容開源詞庫匯入與六口音自動音系適配工具
│   ├── migrate_dieghv.py       # 由原版 dieghv 遷移至規範 TSV 之可重現腳本
│   └── tests/                  # 分模組單元與整合測試（7 個測試模組）
├── CONTRIBUTING.md             # 貢獻指南（涵蓋非開發者回報與 PR 開發流程）
└── LICENSE                     # GNU General Public License v3.0
```

---

## 開發者與貢獻者快速開始

只需 **Python 3.10+**（不需安裝任何第三方套件）：

```bash
# 1. 校驗 TSV 詞庫與 JSON 配置（加上 --fix 可自動排序並正規化欄位）
python3 scripts/validate.py

# 2. 執行單元與整合測試
python3 -m unittest discover -s scripts/tests -v

# 3. 編譯 Rime 詞典與 48 個輸入方案（含帶調版）至 dist/rime/
python3 scripts/build.py

# 4. 同時打包全平台開箱即用 Release ZIP 至 dist/releases/
python3 scripts/build.py --release --version v0.1.0-local

# 5. 更新 README 與 docs/METRICS.md 中的詞庫統計數據
python3 scripts/stats.py --update

# 6. CLI 查詢字詞、預覽四種拼寫方案、比較口音或檢視語意 Diff
python3 scripts/lookup.py search 骹 --preview
python3 scripts/lookup.py preview "ziah8 bung7" --layer C,B --all-accents
python3 scripts/lookup.py compare dieziu dioion --limit 20
python3 scripts/lookup.py diff --git origin/main
```

想補充漏字、白讀音或日常潮汕話詞彙？歡迎閱讀 **[貢獻指南（CONTRIBUTING.md）](CONTRIBUTING.md)** 與 **[詞庫規範（docs/SCHEMA.md）](docs/SCHEMA.md)**！

---

## 授權與致謝

- 本項目採用 **[GNU General Public License v3.0](LICENSE)** 開源授權。
- 衷心感謝 [kahaani/dieghv](https://github.com/kahaani/dieghv)（騰達，GPL-3.0）奠定的六口音字音基礎，以及 [Rime 中州韻輸入法引擎](https://rime.im/) 社群。
- 詞庫擴充與文白／用字標記整合自以下與 GPL-3.0 相容的開源資料：
  - [Language-Preservation-Community/Teochew-Rime](https://github.com/Language-Preservation-Community/Teochew-Rime)（GPL-3.0）— 家己人潮拼方案、候選字文白／來源注釋寫法與考證詞條。
  - [hokkien-writing/dataset](https://github.com/hokkien-writing/dataset)（MIT）與 [OpenTeochew/rime-teochew](https://github.com/OpenTeochew/rime-teochew)（Apache-2.0）— 潮州話採集詞條及 1841–1888 年公有領域汕頭／潮州方言辭書數位化字詞（經繁體篩選並自動適配至六種潮汕口音）。
