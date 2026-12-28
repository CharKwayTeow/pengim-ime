# 規範詞庫與方案設計文件（Schema Specification）

**中文** | [English](SCHEMA.en.md)

本文件是 `pengim-ime` 統一詞庫檔案（`data/characters.tsv`、`data/phrases.tsv`）與設定檔（`config/accents.json`、`config/frontends.json`）的完整規範說明。

---

## 1. 設計原則

1. **單一資料來源（Single Source of Truth）：** 請勿手動修改生成的 Rime `*.dict.yaml` 或 `*.schema.yaml`。所有 6 種口音與 4 種拼寫前端皆由 `data/*.tsv` 與 `config/*.json` 透過腳本確定性編譯產生。
2. **數據與引擎解耦：** 以乾淨、規範化的 TSV 儲存詞庫，方便在 Git 中進行單行 diff 審查、用 Excel／Google Sheets 編輯、在 CI 中自動校驗，並保留未來匯出至 SQLite、JSON、網頁查字典或其他輸入法引擎的彈性。
3. **一音一行：** 每一行代表一組 `(字/詞, 潮拼讀音)` 及其適用的口音集合與語言學標註。

---

## 2. 檔案格式要求

`data/characters.tsv` 與 `data/phrases.tsv` 皆須遵守以下規則（由 `scripts/validate.py` 自動檢查）：

- **字元編碼：** UTF-8（**無 BOM**）
- **換行符號：** LF（`\n`），檔案結尾須保留一個換行符
- **分隔符號：** 單個 Tab（`\t`），每行固定 **7 欄**（欄位內容不可含 Tab 或換行）
- **排序規則：** 依 `(char/phrase, pengim)` 字典序排序 — 執行 `python3 scripts/validate.py --fix` 可自動排序並正規化欄位。
- **字頭用字：** 統一採用 **繁體字**（比照 OpenCC 與原版 `dieghv` 習慣）。使用者在 Rime 中切換簡體輸出時，會由內建的 `simplifier` 自動轉換。

---

## 3. 欄位說明

### `data/characters.tsv`
表頭：`char	pengim	accents	layer	weight	source	note`

### `data/phrases.tsv`
表頭：`phrase	pengim	accents	layer	weight	source	note`

| 欄位 | 必填 | 格式與語義 | 範例 |
| :--- | :---: | :--- | :--- |
| `char` / `phrase` | 是 | `characters.tsv`：單一 Unicode 字元（支援擴展區生僻字如 `𨑨`）。`phrases.tsv`：2 字及以上潮語詞彙。不可含空白。 | `潮`、`囥`、`食飯`、`𨑨迌` |
| `pengim` | 是 | 規範內部拼寫採用 **`dieghv` 潮語拼音**，每個音節必須帶聲調數字 `1–8`；詞彙各音節以單個半形空格分隔（音節數須等於字數，除非 `layer` 標記為 `F` 合音）。 | `die5`、`kng3`、`ziah8 bung7` |
| `accents` | 是 | 適用口音表達式：支援 `all`、逗號分隔口音代號，或 `all,-<口音>` 排除寫法。不可含空格。 | `all`、`dieziu,tenghai`、`all,-dioion` |
| `layer` | 否 | 文白讀／用字類型標記（見 §5，多標記以逗號分隔，按 `L,C,B,S,J,H,F,T` 排序）。有填寫時會在 Rime 候選詞旁顯示注釋；不確定請留空。 | `C`、`L`、`C,B`、`C,J` |
| `weight` | 否 | 可選的 Rime 權重：非負整數（如 `200`）或百分比（如 `50%`）。**一般單字請留空**（原因見 §6）。 | *（留空）*、`200`、`50%` |
| `source` | 否 | 簡短來源代號，便於追溯資料出處。 | `dieghv`、`dieghv-ext`、`community`、`xinchaoshan1997` |
| `note` | 否 | 補充說明：釋義、例詞、方言備註或詳細辭書頁碼。 | `白讀（分物）`、`《新潮汕字典》第2版 p.571` |

---

## 4. 六種口音代號與精簡語法

六種口音定義於 `config/accents.json`，規範排序固定如下：

| 口音代號 | 中文名稱 | 英文名稱（傳統潮語譯名） |
| :--- | :--- | :--- |
| `dieziu` | 潮州 | Teochew |
| `suantau` | 汕頭 | Swatow |
| `tenghai` | 澄海 | Tenghai |
| `riaupeng` | 饒平 | Jaopeng |
| `gekion` | 揭陽 | Kityang |
| `dioion` | 潮陽 | Teoyeo |

**規範精簡寫法**（可由 `scripts/validate.py --fix` 自動轉換）：
- **全部 6 種口音皆同音：** `all`
- **6 種之中有 5 種同音：** `all,-<例外口音>`（例如 `語 ghv2` 寫作 `all,-dioion`，僅潮陽另記 `ghu2`）
- **1 至 4 種口音：** 依規範順序以逗號分隔（例如 `潮 die5` 寫作 `dieziu,tenghai`；`潮 dio5` 寫作 `suantau,riaupeng,gekion,dioion`）

> **唯一性規則：** 同一個 TSV 檔案中，不可出現重複的 `(字/詞, 讀音, 口音)` 組合——即使分屬兩行且透過 `all` 與單一口音重疊亦會被校驗器攔截。

---

## 5. 文白與用字標記（`layer` 欄位）

`layer` 用於標記**文白異讀**與**用字性質**，編譯為 Rime 詞典後會自動於候選字旁以 `【…】` 顯示（如 `bung⁷【白】`、`ga¹ gi⁷ nang⁵【白借】`）：

| 代碼 | 顯示標籤 | 含義 | 範例 |
| :---: | :---: | :--- | :--- |
| `L` | 文讀 | 讀書音（文讀音） | `分 hung1`、`貼 tiep4`、`飯 hueng6` |
| `C` | 白讀 | 日常口語白話音 | `分 bung1`、`貼 dah4`、`飯 bung7` |
| `B` | 本字 | 經考證之本字／正字 | `囥 kng3`、`𨑨迌 tik4 to5`、`㩼 zoi7` |
| `S` | 俗字 | 民間通行俗寫字 | `傢俬 ge1 si1` |
| `J` | 借字 | 同音假借字 | `膠己人 ga1 gi7 nang5` |
| `H` | 訓讀 | 借義不借音的訓讀字 | `多 zoi7`、`那 hia2` |
| `F` | 合音 | 兩字合讀為一音節（允許詞彙音節數少於字數） | `勿愛 mai3` |
| `T` | 臺語 | 借鑑臺語／閩南語通行用字 | `查埔 da1 bou1`、`查某 da1 bhou2` |

- 若無法確定字源或文白屬性，請**保持留空**，切勿臆測。（自原版 `dieghv` 匯入的基礎字音預設留空，留待後續逐步考訂。）
- 多個標記以逗號分隔並按 `L,C,B,S,J,H,F,T` 排序，如 `C,B` 在候選註釋中會顯示為 `【白本】`。

---

## 6. 權重（`weight`）與 Rime 預設詞庫的關係

編譯生成的 `*.dict.yaml` 預設開啟 `use_preset_vocabulary: true`，借用 Rime 內建的常用漢語詞頻表（`essay.txt`），讓常用字與現代通用漢語詞彙自然排在前面。

- **一般單字請將 `weight` 留空：** 留空時 Rime 會自動繼承 `essay.txt` 的自然字頻；若給所有單字填上固定數值（如 `100`），會覆蓋自然字頻，導致冷僻字與常用字並列。
- **何時填寫 `weight`：**
  - 需要把常用潮汕白讀詞彙（如 `食茶`、`呾話`、`做呢`、`炒粿條`）排在單字組合之前（例如填入 `150` 或 `200`）；
  - 或需要微調特定冷僻讀音的權重（如填入百分比 `10%` 降權）。

---

## 7. 規範內部音系（`pengim` 欄位）

`data/*.tsv` 採用 **`dieghv` 的純 ASCII 潮語拼音（帶調號 `1–8`）** 作為內部標準表示，因為它無損、純 ASCII、便於輸入與腳本處理，且能無縫轉換為四種拼寫前端：

- **聲母（18 個）：** *（零聲母）*、`b`、`bh`、`c`、`d`、`g`、`gh`、`h`、`k`、`l`、`m`、`n`、`ng`、`p`、`r`、`s`、`t`、`z`
- **元音字母：** `a`、`e`（[e]）、`i`、`o`、`u`、`v`（[ɯ] / [ɤ]）
- **自成音節鼻音：** `m`、`mh`、`ng`、`ngh`（`ng`/`ngh` 可配聲母，如 `mng5`、`hng5`、`tng1`、`hngh4`）
- **韻尾：**
  - 開尾與鼻化尾：`-n`（鼻化，如 `dan3`、`sian1`）
  - 鼻音韻尾：`-m`、`-ng`
  - 入聲塞音韻尾：`-p`、`-k`、`-h`
- **入聲與調號一致規則（校驗器強制檢查）：**
  - **4 調、8 調**（陰入、陽入）**必須**以 `-p`、`-k` 或 `-h` 結尾。
  - **1、2、3、5、6、7 調**（舒聲）**不可**以 `-p`、`-k` 或 `-h` 結尾。

### 四種拼寫前端對照表（`config/frontends.json`）

| 語音項目／例字 | 潮語拼音 (`<口音>`) | 省教潮拼 (`<口音>_60`) | 潮語羅馬字 (`<口音>_mtr`) | 家己人潮拼 (`<口音>_ggn`) |
| :--- | :--- | :--- | :--- | :--- |
| 塞音（不／普／無） | `b / p / bh` | `b / p / bh` | `p / ph / b` | `b / p / bh` |
| 塞擦音與 `/dz/`（食／草／日） | `z / c / r` | `z / c / r` | `ts / tsh / j` | `j / ch / y` |
| 元音 `/ɯ/`（語、汝、去） | `v`（`ghv`、`lv`、`kv`） | `e`（`ghe`、`le`、`ke`） | `ur`（便捷鍵 `v`） | `eu`（便捷鍵 `v`） |
| 元音 `/e/`（茶、青） | `e`（`de`、`cen`） | `ee` 或 `v`（`dee`、`ceen`） | `e`（`te`、`tshen`） | `e`（`de`、`chen`） |
| `au` 與 `ao`（草、好） | `au`（兼容 `ao`） | `ao` | `au` | `ao` |
| 鼻音韻 `ng`（園、門） | `ng`（`hng`、`mng`） | `en`（`hen`、`men`） | `ng`（`hng`、`mng`） | `en`（`hen`、`men`） |
| 入聲韻尾（十、北、食） | `-p / -k / -h` | `-b / -g / -h` | `-p / -k / -h` | `-p / -k / -h` |
| 鼻化韻（呾、鼻） | `-n`（顯示 `ⁿ`，可省略） | `-n`（可省略） | `-n`（顯示 `ⁿ`，可省略） | `-n`（顯示 `ⁿ`，可省略） |

---

## 8. 條目範例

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
