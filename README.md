# 潮拼輸入法（pengim-ime）

**中文** | [English](README.en.md)

一套開源、多口音的 **潮州話拼音（潮拼 / Peng'im）** 統一詞庫與 Rime 輸入方案建置項目，支援 **6 種潮汕口音** 與 **4 種拼音方案**，可在 Windows、macOS、Linux、Android、iOS 全平台使用。

> **傳承與 GPL-3.0 授權聲明：** `pengim-ime` 是基於 [kahaani/dieghv](https://github.com/kahaani/dieghv)（原作者騰達 / Tenda Huang，最後更新於 2019 年）獨立延續並持續維護的分支項目，完整保留原始 Git 提交歷史與 **GPL-3.0** 授權協議。相較於原版 `dieghv`，本項目主要改進包括：將六份人工分別維護的 `*.dict.yaml` 整合為單一規範化 TSV 詞庫（實踐原項目 [Issue #9](https://github.com/kahaani/dieghv/issues/9) 構想）、自動化校驗與建置腳本、自動發布各口音開箱即用 Release ZIP 壓縮包、新增「家己人潮拼（`*_ggn`）」方案、支援候選字文白/來源標記，以及修復省教潮拼 `êng` 顯示為 `êen` 的錯誤（[Issue #13](https://github.com/kahaani/dieghv/issues/13)）。

---

## 項目特色

- **六種潮汕口音，統一詞庫同步維護：**
  - 潮州（`dieziu`）· 汕頭（`suantau`）· 澄海（`tenghai`）· 饒平（`riaupeng`）· 揭陽（`gekion`）· 潮陽（`dioion`）
- **四種拼寫前端（共 24 個 Rime 輸入方案）：**
  - **潮語拼音**（`<口音>`）— 沿用 `dieghv` 潮語拼音（預設）
  - **省教潮拼**（`<口音>_60`）— 1960 年廣東省教育部門《潮州話拼音方案》
  - **潮語羅馬字**（`<口音>_mtr`）— 現代潮語羅馬字（MTR）
  - **家己人潮拼**（`<口音>_ggn`）— 家己人（Gaginang）潮拼方案
- **內建繁簡切換與反查：** 透過 OpenCC 支援繁體／簡體即時切換，並支援以 `` ` `` 鍵透過普通話拼音反查潮州音。
- **數據與引擎解耦：** 所有單字與潮語詞彙皆以乾淨易讀的 TSV 檔案維護（`data/characters.tsv`、`data/phrases.tsv`），既可自動編譯為 Rime 方案，未來亦便於匯出至 SQLite、JSON 或其他輸入法引擎。
- **零外部依賴工具鏈：** 僅需 Python 3 標準庫即可在本地校驗、測試與編譯，無需 `pip install`。

---

## 詞庫收錄統計

<!-- METRICS:START -->
- **收錄不重複單字**：**7,496** 字（統一字表 11,527 條讀音，其中 7,492 字覆蓋全部 6 種口音）
- **收錄不重複潮語詞彙**：**162** 詞（統一詞表 245 條讀音，其中 157 詞覆蓋全部 6 種口音）
- **支援方案**：**6** 種口音 × **4** 種拼寫方案 ＝ **24** 個 Rime 輸入方案

| 口音 | 代號 | 支援單字數 | 單字讀音數 | 支援潮語詞彙數 | 詞彙讀音數 |
| :--- | :--- | ---: | ---: | ---: | ---: |
| 潮州（Teochew） | `dieziu` | 7,495 | 8,608 | 162 | 166 |
| 汕頭（Swatow） | `suantau` | 7,495 | 8,640 | 161 | 165 |
| 澄海（Tenghai） | `tenghai` | 7,492 | 8,583 | 157 | 161 |
| 饒平（Jaopeng） | `riaupeng` | 7,492 | 8,591 | 157 | 161 |
| 揭陽（Kityang） | `gekion` | 7,493 | 8,592 | 157 | 161 |
| 潮陽（Teoyeo） | `dioion` | 7,493 | 8,589 | 157 | 161 |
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
│   ├── build.py                # 編譯 dist/rime/*.yaml 與 dist/releases/*.zip
│   ├── stats.py                # 計算詞庫統計指標並自動更新文件
│   ├── migrate_dieghv.py       # 由原版 dieghv 遷移至規範 TSV 之可重現腳本
│   └── tests/                  # 分模組單元與整合測試（common / validate / build / migrate / stats）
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

# 3. 編譯 Rime 詞典與輸入方案至 dist/rime/
python3 scripts/build.py

# 4. 同時打包全平台開箱即用 Release ZIP 至 dist/releases/
python3 scripts/build.py --release --version v0.1.0-local

# 5. 更新 README 與 docs/METRICS.md 中的詞庫統計數據
python3 scripts/stats.py --update
```

想補充漏字、白讀音或日常潮汕話詞彙？歡迎閱讀 **[貢獻指南（CONTRIBUTING.md）](CONTRIBUTING.md)** 與 **[詞庫規範（docs/SCHEMA.md）](docs/SCHEMA.md)**！

---

## 授權與致謝

- 本項目採用 **[GNU General Public License v3.0](LICENSE)** 開源授權。
- 衷心感謝 [kahaani/dieghv](https://github.com/kahaani/dieghv)（騰達）奠定的優秀字音基礎，以及 [Rime 中州韻輸入法引擎](https://rime.im/) 社群。
- 家己人潮拼方案與候選詞文白／來源注釋寫法借鑑自 [Language-Preservation-Community/Teochew-Rime](https://github.com/Language-Preservation-Community/Teochew-Rime)（GPL-3.0）。
