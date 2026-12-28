## 修改摘要（Summary）

- 改動內容（例如：補充白讀字音、新增潮語詞彙、修正拼寫規則）：
- 關聯 Issue：#

## 貢獻者檢查清單（Contributor Checklist）

- [ ] 僅修改規範來源檔（`data/*.tsv`、`config/*.json`、`scripts/`、`docs/`），未提交 `dist/` 生成檔
- [ ] 已執行 `python3 scripts/validate.py --fix` 且無任何錯誤
- [ ] 已執行 `python3 -m unittest discover -s scripts/tests -v` 並全數通過
- [ ] 新增字詞已使用繁體字頭並填寫 `source`／`note` 出處
- [ ] 確認引用的外部資料符合 **GPL-3.0** 授權相容要求
- [ ] （可選）若大量增補字詞，已執行 `python3 scripts/stats.py --update` 更新統計指標
