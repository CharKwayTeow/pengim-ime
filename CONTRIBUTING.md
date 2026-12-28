# 貢獻指南（Contributing）

**中文** | [English](CONTRIBUTING.en.md)

無論是回報一個漏收的白讀字、補充日常潮汕話詞彙、校正特定口音差異，還是改進建置腳本與文件，都非常歡迎您的參與！

修改詞庫前，建議先閱讀 **[詞庫與方案規範（docs/SCHEMA.md）](docs/SCHEMA.md)** 了解各欄位規則與音系約定。

---

## 方式一：不會用 Git？直接提 Issue 即可！

如果您平常不寫程式，只是在打字時發現少了某個潮汕字音或常用詞彙，完全不需要操作 Git：

1. 前往本倉庫的 **Issues → New Issue**。
2. 選擇 **「補充漏字、讀音或潮語詞彙（Missing character, reading, or Teochew phrase）」**。
3. 填寫字詞、您所知的讀音／聲調、所屬口音，以及釋義或辭書出處。

維護者核對潮拼與聲調後，便會協助收錄至 `data/*.tsv`。

---

## 方式二：透過 Pull Request 直接貢獻

### 環境需求
- **Python 3.10+**（所有腳本皆僅使用 Python 標準庫，**無需 `pip install`**）
- **Git**

### 開發與提交流程

1. **Fork 並 Clone 倉庫**，建立新的功能分支：
   ```bash
   git checkout -b add-teochew-phrases
   ```

2. **僅編輯規範來源檔：**
   - 單字與白讀音補充 → `data/characters.tsv`
   - 潮語多字詞彙補充 → `data/phrases.tsv`
   - 口音或拼寫規則調整 → `config/accents.json`、`config/frontends.json`
   - *請勿將 `dist/` 下生成的檔案提交至 Git*（已列入 `.gitignore`，由 CI 自動建置）。

3. **執行自動整理與校驗：**
   ```bash
   python3 scripts/validate.py --fix
   ```
   此指令會自動依 `(字/詞, 讀音)` 排序、將 `accents` 與 `layer` 欄位正規化，並嚴格檢查：
   - UTF-8 無 BOM、LF 換行、固定 7 欄 TSV 格式
   - 合法潮拼結構與入聲（`4`/`8` 調 ↔ `-p/-k/-h`）一致性
   - 跨口音表達式不可出現重複的 `(字/詞, 讀音, 口音)`
   - 合法的 `layer` 代碼（`L, C, B, S, J, H, F, T`）與 `weight` 格式
   - 詞彙音節數與字數相符（合音詞需標記 `F`）

4. **更新詞庫統計數據（若修改了 `data/*.tsv` 或 `config/*.json`）：**
   ```bash
   python3 scripts/stats.py --update
   ```

5. **執行測試套件：**
   ```bash
   python3 -m unittest discover -s scripts/tests -v
   ```

6. **本地編譯與輔助檢視（推薦）：**
   ```bash
   python3 scripts/build.py
   # 預覽新讀音在四種前端與六種口音的呈現效果
   python3 scripts/lookup.py preview "ziah8 bung7" --layer C,B --all-accents
   # 檢視本次修改相對於 main 的語意 Diff
   python3 scripts/lookup.py diff --git origin/main
   ```
   將生成的 `dist/rime/*.yaml` 複製至您的 Rime 用戶資料夾，點選「重新部署」後實際試打新增的字詞。

7. **提交 Commit 並開啟 Pull Request：**
   - 建議將詞庫增補與腳本／架構修改拆為不同 Commit，方便審查。
   - 在 PR 描述中簡述改動內容並註明讀音參考出處。

---

## 資料品質與授權規範

1. **統一使用繁體字頭：** `data/characters.tsv` 與 `data/phrases.tsv` 請一律使用繁體字（比照 OpenCC 習慣），簡體輸出由 Rime 內建繁簡轉換處理。
2. **謹慎標註適用口音：**
   - 請使用帶聲調數字 `1–8` 的規範 `dieghv` 潮語拼音（見 [`docs/SCHEMA.md`](docs/SCHEMA.md) §7）。
   - 若您僅能確認某一地區的讀音（例如僅確定潮州音 `dieziu` 或汕頭音 `suantau`），請只填寫該口音，切勿直接標記 `all`；其他口音留待各地鄉親補充。
3. **註明來源：** 請在 `source` 填寫簡短來源（如 `community`、`xinchaoshan1997`），並在 `note` 簡述意思、例詞或辭書頁碼。
4. **一般單字 `weight` 請留空：** 僅在需要主動提升特定白讀詞彙排名或降低冷僻讀音權重時填寫（見 [`docs/SCHEMA.md`](docs/SCHEMA.md) §6）。
5. **嚴格遵守 GPL-3.0 授權相容性：**
   - 本倉庫採用 **GPL-3.0** 授權。
   - **允許納入的資料來源：** 貢獻者原創整理、公有領域（Public Domain）、**CC0**、**MIT**、**Apache-2.0**、**BSD** 或 **GPL-3.0** 授權之開放資料（須保留必要出處聲明）。
   - **禁止納入的資料來源：** 未經授權批量爬取的商業／版權字典網站，以及與 GPL-3.0 不相容的 **CC BY-NC**（非商業）或 **CC BY-ND**（禁止改作）資料集。

---

## 維護者指南：發布新版本（Release）

`.github/workflows/release.yml` 會在推送 `v*` 標籤時自動校驗、測試、打包六種單口音 ZIP 與全口音合集 ZIP，並自動將最新詞庫統計寫入 GitHub Release 說明：

```bash
# 確認 main 分支乾淨且統計數據已更新
git checkout main && git pull
python3 scripts/stats.py --update

# 建立並推送版本標籤
git tag -a v0.1.0 -m "Release v0.1.0"
git push origin v0.1.0
```

亦可在 GitHub 網頁前往 **Actions → Release → Run workflow** 手動觸發指定標籤的發布流程。
