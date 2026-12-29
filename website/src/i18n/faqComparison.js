/**
 * Single source of truth for the trilingual FAQ and peer Teochew Rime comparison.
 * Imported by both FaqAndComparison.jsx (visible page) and scripts/prerender.mjs
 * (FAQPage JSON-LD structured data and llms.txt) so visible copy and structured
 * data always match verbatim.
 */

export const COMPARISON_PROJECTS = [
  {
    id: 'pengim-ime',
    name: {
      'zh-Hant': 'pengim-ime（本項目）',
      'zh-Hans': 'pengim-ime（本项目）',
      en: 'pengim-ime (this project)',
    },
    url: 'https://github.com/CharKwayTeow/pengim-ime',
    highlight: true,
  },
  {
    id: 'dieghv',
    name: {
      'zh-Hant': 'kahaani/dieghv',
      'zh-Hans': 'kahaani/dieghv',
      en: 'kahaani/dieghv',
    },
    url: 'https://github.com/kahaani/dieghv',
    highlight: false,
  },
  {
    id: 'teochew-rime',
    name: {
      'zh-Hant': 'LPC / Teochew-Rime',
      'zh-Hans': 'LPC / Teochew-Rime',
      en: 'LPC / Teochew-Rime',
    },
    url: 'https://github.com/Language-Preservation-Community/Teochew-Rime',
    highlight: false,
  },
  {
    id: 'rime-teochew',
    name: {
      'zh-Hant': 'OpenTeochew / rime-teochew',
      'zh-Hans': 'OpenTeochew / rime-teochew',
      en: 'OpenTeochew / rime-teochew',
    },
    url: 'https://github.com/OpenTeochew/rime-teochew',
    highlight: false,
  },
];

export const FAQ_COMPARISON = {
  'zh-Hant': {
    kicker: '05 · FAQ & Ecosystem Comparison',
    title: '常見問題與開源潮語 Rime 方案對比',
    desc: '快速了解如何選擇潮汕口音與拼寫方案，以及 pengim-ime 與社群其他優秀潮州話 Rime 項目的定位差異。',
    comparisonTitle: '開源潮州話 Rime 方案特性對比',
    comparisonColFeature: '項目',
    comparisonRows: [
      {
        feature: '開源授權',
        cells: ['GPL-3.0', 'GPL-3.0', 'GPL-3.0', 'Apache-2.0'],
      },
      {
        feature: '口音覆蓋',
        cells: [
          '6 種口音由單一規範 TSV 同源編譯（潮州／汕頭／澄海／饒平／揭陽／潮陽）',
          '6 種口音分別維護 6 份 .dict.yaml（奠基原版）',
          '沿用 6 口音檔＋整合 teochew 詞典',
          '統一潮州話詞典',
        ],
      },
      {
        feature: '拼音／羅馬字前端',
        cells: [
          '4 套前端：潮語拼音、省教潮拼、MTR、家己人潮拼（*_ggn）',
          '3 套前端：潮語拼音、省教潮拼、MTR',
          '潮語拼音、省教潮拼、MTR，並首創家己人方案（teochew_ggn）',
          '白話字（PUJ）＋潮州話拼音（DP），支援漢字／羅馬字混排',
        ],
      },
      {
        feature: '聲調輸入',
        cells: [
          '預設免調＋選填 *_tone 帶調版（1–8）',
          '免調',
          '免調',
          '數字標調自動轉聲調符號（Lua 過濾器）',
        ],
      },
      {
        feature: '反查支援',
        cells: ['普通話拼音反查（`）', '普通話拼音反查', '普通話拼音反查', '普通話＋英文反查'],
      },
      {
        feature: '安裝包與線上工具',
        cells: [
          '自動建置單口音／合集 ZIP＋瀏覽器線上試打與六口音對比網站',
          '手動部署＋配套《潮語拼音教程》',
          '手動部署',
          '提供建置腳本與 Lua 過濾器',
        ],
      },
      {
        feature: '最適合情境',
        cells: [
          '需要六口音分腔、四種潮拼（含家己人）、可選帶調與線上試打',
          '參考原版設計與閱讀《潮語拼音教程》',
          '參考家己人社群原始考證',
          '需要白話字（PUJ）、羅馬字混打或英文反查',
        ],
      },
    ],
    faqTitle: '常見問題（FAQ）',
    faqs: [
      {
        q: '如何在 Windows、macOS、Linux、Android 或 iOS 上輸入潮州話？',
        a: '先為裝置安裝對應的 Rime 輸入法客戶端：Windows 用小狼毫（Weasel）、macOS 用鼠鬚管（Squirrel）或 Fcitx5-macOS、Linux 用 Fcitx5-Rime 或 IBus-Rime、Android 用 Fcitx5-Android＋Rime 插件或同文（Trime）、iOS 用元書輸入法或倉輸入法（Hamster）。接著從 GitHub Releases 下載對應口音的 pengim-ime-*.zip 解壓（iOS 可直接壓縮包匯入）並重新部署即可使用；也可直接在本站線上試打台免安裝體驗。',
      },
      {
        q: 'pengim-ime 與 kahaani/dieghv 是什麼關係？',
        a: 'pengim-ime 是基於騰達（kahaani/dieghv，最後更新於 2019 年）獨立延續並持續維護的 GPL-3.0 開源分支，完整保留原始提交歷史。相較原版，本項目將六份分開維護的詞典整合為單一規範 TSV 詞庫（13,284 單字、2,803 詞彙），加入自動化音系校驗與 Release ZIP 打包，新增「家己人潮拼（*_ggn）」與選填帶調方案（*_tone）、候選文白／來源標記，修復省教潮拼 êng → êen 錯誤，並提供線上試打與六口音查音網站。',
      },
      {
        q: '六種潮汕口音應該怎麼選？',
        a: '依您日常口音選擇即可：潮州（dieziu，府城腔，保留 -m/-p 並相容新派模糊音）、汕頭（suantau，市區通行音）、澄海（tenghai，韻尾併歸 -ng/-k/-h、「潮」讀 die5）、饒平（riaupeng，「潮」讀 dio5）、揭陽（gekion，保留 -m/-p、「𨑨」讀 tek4）、潮陽（dioion，/ɯ/ 多讀 -u，如「語 ghu2」、「事 su7」）。不確定時建議先試 dieziu 或 suantau，或直接下載 all 六口音合集按 F4 隨時切換。',
      },
      {
        q: '四種拼寫方案（潮語拼音、省教潮拼、MTR、家己人）該選哪一套？',
        a: '四套拼寫前端共用同一份六口音詞庫，按您的拼寫習慣挑選即可：潮語拼音（預設）適合日常鍵盤打字（v 表 /ɯ/、入聲 -p/-k/-h）；省教潮拼（*_60）對應 1960 年廣東省教方案（e/ê、-b/-g/-h、ao）；潮語羅馬字（*_mtr）聲母接近閩南羅馬字（p/ph/b、ts/tsh/j、ur）；家己人潮拼（*_ggn）則對應海外社群與 WhatTCSay 常用的家己人拼音（j/ch/y、eu、ao）。',
      },
      {
        q: '打字一定要輸入聲調嗎？是否支援簡體中文？',
        a: '不必強迫輸聲調。標準方案預設免調，數字鍵 1–9 固定選字；若想以聲調 1–8 精準篩選同音字（如 die5、ziah8），按 F4 或 Ctrl+` 切換至對應的 *_tone 帶調方案即可（聲調仍為選填）。同時內建 OpenCC 繁簡切換，在 F4 選單可隨時切換繁體「漢字」與簡體「汉字」。',
      },
      {
        q: '忘記某字的潮州音或發現漏字漏詞怎麼辦？',
        a: '打字時忘記某字的潮州音，只要先輸入反引號 ` 再打普通話拼音（例如 `chao），候選列即會顯示對應的潮拼讀音與聲調。若發現漏字、漏詞或地域讀音差異，無需會寫程式，直接到 GitHub 提交「新增漏字／詞彙」Issue，或向 data/characters.tsv、data/phrases.tsv 發起 Pull Request 即可參與完善詞庫。',
      },
    ],
  },

  'zh-Hans': {
    kicker: '05 · FAQ & Ecosystem Comparison',
    title: '常见问题与开源潮语 Rime 方案对比',
    desc: '快速了解如何选择潮汕口音与拼写方案，以及 pengim-ime 与社区其他优秀潮州话 Rime 项目的定位差异。',
    comparisonTitle: '开源潮州话 Rime 方案特性对比',
    comparisonColFeature: '项目',
    comparisonRows: [
      {
        feature: '开源授权',
        cells: ['GPL-3.0', 'GPL-3.0', 'GPL-3.0', 'Apache-2.0'],
      },
      {
        feature: '口音覆盖',
        cells: [
          '6 种口音由单一规范 TSV 同源编译（潮州／汕头／澄海／饶平／揭阳／潮阳）',
          '6 种口音分别维护 6 份 .dict.yaml（奠基原版）',
          '沿用 6 口音档＋整合 teochew 词典',
          '统一潮州话词典',
        ],
      },
      {
        feature: '拼音／罗马字前端',
        cells: [
          '4 套前端：潮语拼音、省教潮拼、MTR、家己人潮拼（*_ggn）',
          '3 套前端：潮语拼音、省教潮拼、MTR',
          '潮语拼音、省教潮拼、MTR，并首创家己人方案（teochew_ggn）',
          '白话字（PUJ）＋潮州话拼音（DP），支持汉字／罗马字混排',
        ],
      },
      {
        feature: '声调输入',
        cells: [
          '默认免调＋选填 *_tone 带调版（1–8）',
          '免调',
          '免调',
          '数字标调自动转声调符号（Lua 过滤器）',
        ],
      },
      {
        feature: '反查支持',
        cells: ['普通话拼音反查（`）', '普通话拼音反查', '普通话拼音反查', '普通话＋英文反查'],
      },
      {
        feature: '安装包与在线工具',
        cells: [
          '自动构建单口音／合集 ZIP＋浏览器在线试打与六口音对比网站',
          '手动部署＋配套《潮语拼音教程》',
          '手动部署',
          '提供构建脚本与 Lua 过滤器',
        ],
      },
      {
        feature: '最适合场景',
        cells: [
          '需要六口音分腔、四种潮拼（含家己人）、可选带调与在线试打',
          '参考原版设计与阅读《潮语拼音教程》',
          '参考家己人社区原始考证',
          '需要白话字（PUJ）、罗马字混打或英文反查',
        ],
      },
    ],
    faqTitle: '常见问题（FAQ）',
    faqs: [
      {
        q: '如何在 Windows、macOS、Linux、Android 或 iOS 上输入潮州话？',
        a: '先为设备安装对应的 Rime 输入法客户端：Windows 用小狼毫（Weasel）、macOS 用鼠须管（Squirrel）或 Fcitx5-macOS、Linux 用 Fcitx5-Rime 或 IBus-Rime、Android 用 Fcitx5-Android＋Rime 插件或同文（Trime）、iOS 用元书输入法或仓输入法（Hamster）。接着从 GitHub Releases 下载对应口音的 pengim-ime-*.zip 解压（iOS 可直接压缩包导入）并重新部署即可使用；也可直接在本站在线试打台免安装体验。',
      },
      {
        q: 'pengim-ime 与 kahaani/dieghv 是什么关系？',
        a: 'pengim-ime 是基于腾达（kahaani/dieghv，最后更新于 2019 年）独立延续并持续维护的 GPL-3.0 开源分支，完整保留原始提交历史。相较原版，本项目将六份分开维护的词典整合为单一规范 TSV 词库（13,284 单字、2,803 词汇），加入自动化音系校验与 Release ZIP 打包，新增「家己人潮拼（*_ggn）」与选填带调方案（*_tone）、候选文白／来源标记，修复省教潮拼 êng → êen 错误，并提供在线试打与六口音查音网站。',
      },
      {
        q: '六种潮汕口音应该怎么选？',
        a: '按您日常口音选择即可：潮州（dieziu，府城腔，保留 -m/-p 并兼容新派模糊音）、汕头（suantau，市区通行音）、澄海（tenghai，韵尾并归 -ng/-k/-h、「潮」读 die5）、饶平（riaupeng，「潮」读 dio5）、揭阳（gekion，保留 -m/-p、「𨑨」读 tek4）、潮阳（dioion，/ɯ/ 多读 -u，如「语 ghu2」、「事 su7」）。不确定时建议先试 dieziu 或 suantau，或直接下载 all 六口音合集按 F4 随时切换。',
      },
      {
        q: '四种拼写方案（潮语拼音、省教潮拼、MTR、家己人）该选哪一套？',
        a: '四套拼写前端共用同一份六口音词库，按您的拼写习惯挑选即可：潮语拼音（默认）适合日常键盘打字（v 表 /ɯ/、入声 -p/-k/-h）；省教潮拼（*_60）对应 1960 年广东省教方案（e/ê、-b/-g/-h、ao）；潮语罗马字（*_mtr）声母接近闽南罗马字（p/ph/b、ts/tsh/j、ur）；家己人潮拼（*_ggn）则对应海外社区与 WhatTCSay 常用的家己人拼音（j/ch/y、eu、ao）。',
      },
      {
        q: '打字一定要输入声调吗？是否支持简体中文？',
        a: '不必强迫输声调。标准方案默认免调，数字键 1–9 固定选字；若想以声调 1–8 精准筛选同音字（如 die5、ziah8），按 F4 或 Ctrl+` 切换至对应的 *_tone 带调方案即可（声调仍为选填）。同时内置 OpenCC 繁简切换，在 F4 菜单可随时切换繁体「漢字」与简体「汉字」。',
      },
      {
        q: '忘记某字的潮州音或发现漏字漏词怎么办？',
        a: '打字时忘记某字的潮州音，只要先输入反引号 ` 再打普通话拼音（例如 `chao），候选列即会显示对应的潮拼读音与声调。若发现漏字、漏词或地域读音差异，无需会写代码，直接到 GitHub 提交「新增漏字／词汇」Issue，或向 data/characters.tsv、data/phrases.tsv 发起 Pull Request 即可参与完善词库。',
      },
    ],
  },

  en: {
    kicker: '05 · FAQ & Ecosystem Comparison',
    title: 'Frequently Asked Questions & Project Comparison',
    desc: "Quick answers on choosing a Chaoshan accent and romanization frontend, plus an overview of how pengim-ime fits alongside other open-source Teochew Rime projects.",
    comparisonTitle: 'Comparison with Other Teochew Rime Projects',
    comparisonColFeature: 'Feature',
    comparisonRows: [
      {
        feature: 'License',
        cells: ['GPL-3.0', 'GPL-3.0', 'GPL-3.0', 'Apache-2.0'],
      },
      {
        feature: 'Regional Accents',
        cells: [
          '6 accents compiled from 1 canonical TSV (dieziu, suantau, tenghai, riaupeng, gekion, dioion)',
          '6 accents in 6 separate .dict.yaml files (original foundation)',
          '6 dieghv accent files + unified teochew dict',
          'Unified Teochew dictionary',
        ],
      },
      {
        feature: 'Romanization Systems',
        cells: [
          "4 frontends: dieghv, 1960 GD Peng'im, MTR, Gaginang (*_ggn)",
          '3 frontends: dieghv, 1960 GD, MTR',
          'dieghv, 1960 GD, MTR, plus pioneered Gaginang (teochew_ggn)',
          "PUJ (Pe̍h-ūe-jī) + DP (Peng'im), with mixed Hanzi/romanization output",
        ],
      },
      {
        feature: 'Tone Input',
        cells: [
          'Toneless default + optional *_tone schemas (1–8)',
          'Toneless',
          'Toneless',
          'Tone numbers with auto-diacritics (via Lua filters)',
        ],
      },
      {
        feature: 'Reverse Lookup',
        cells: ['Mandarin Pinyin (`)', 'Mandarin Pinyin', 'Mandarin Pinyin', 'Mandarin + English reverse lookup'],
      },
      {
        feature: 'Packaging & Web Tools',
        cells: [
          'Prebuilt flat per-accent Release ZIPs + live browser sandbox & 6-accent lexicon comparator',
          'Manual repo install + Gatian tutorial',
          'Manual repo install',
          'Build/release scripts + Lua filters',
        ],
      },
      {
        feature: 'Best fit when you want…',
        cells: [
          "All 6 Chaoshan accents, 4 Peng'im variants (incl. Gaginang), optional tones, and zero-setup browser tryout",
          "The original reference repo and Gatian Peng'im tutorial",
          'Original Gaginang community curation',
          'PUJ (Pe̍h-ūe-jī), mixed romanization typing, or English reverse lookup',
        ],
      },
    ],
    faqTitle: 'Frequently Asked Questions',
    faqs: [
      {
        q: 'How do I type Teochew on Windows, macOS, Linux, Android, or iOS?',
        a: 'Install a Rime client for your device — Weasel (Windows), Squirrel or Fcitx5-macOS (macOS), Fcitx5-Rime or IBus-Rime (Linux), Fcitx5-Android with the Rime plugin or Trime (Android), or Hamster / 元書輸入法 (iOS) — then download a ready-to-install pengim-ime-*.zip bundle from GitHub Releases, extract (or import on iOS), and click Redeploy. You can also test all 6 accents and 4 romanizations immediately in the browser sandbox on this page with zero installation.',
      },
      {
        q: 'How is pengim-ime related to kahaani/dieghv?',
        a: "pengim-ime is an actively maintained, independent GPL-3.0 continuation forked from kahaani/dieghv (by Tenda Huang, last updated in 2019), preserving its full Git history. Compared to upstream dieghv, pengim-ime consolidates the 6 separate dictionaries into a single canonical TSV dataset (13,284 characters and 2,803 phrases), adds automated phonology validation and CI builds, ships flat per-accent Release ZIPs, adds Gaginang Peng'im (*_ggn) and optional tone-digit (*_tone) schemas, adds reading-layer annotations, fixes the 1960 Peng'im êng → êen display bug, and provides a live web sandbox.",
      },
      {
        q: 'Which of the 6 Chaoshan accents should I choose?',
        a: 'Pick the regional variety closest to how you speak: Teochew (dieziu, prefectural standard preserving -m/-p with modern fuzzy -ng/-k), Swatow (suantau, urban coastal variety), Tenghai (tenghai, velarized -ng/-k/-h codas and 潮 die5), Jaopeng (riaupeng, northeastern variety with 潮 dio5), Kityang (gekion, Rongcheng variety with -m/-p and 𨑨 tek4), or Teoyeo (dioion, Lianjiang variety with -u for /ɯ/ such as 語 ghu2 and 事 su7). If you are unsure, start with dieziu or suantau — or download -all.zip and switch accents anytime via F4.',
      },
      {
        q: 'Which romanization frontend should I use (dieghv, 1960 GD, MTR, or Gaginang)?',
        a: "All 4 frontends share the exact same 6-accent lexicon, so pick whichever spelling matches your background: 潮語拼音 (dieghv, default) for everyday ASCII typing (v for /ɯ/, -p/-k/-h); 省教潮拼 (*_60) if you learned the 1960 Guangdong Provincial Education Department scheme (e for /ɯ/, ê, -b/-g/-h, ao); 潮語羅馬字 (*_mtr) if you prefer Hokkien/POJ-like stops (p/ph/b, ts/tsh/j, ur); or 家己人潮拼 (*_ggn) if you use Gaginang / WhatTCSay spelling (j/ch/y, eu, ao).",
      },
      {
        q: 'Do I have to type tones, and does it support Simplified Chinese?',
        a: "No — standard schemas are toneless by default so number keys 1–9 always select candidates immediately. If you want to filter homophones with tones 1–8 (for example die5 or ziah8), press F4 or Ctrl+` to switch to any *_tone schema (tone digits remain optional). Both Traditional and Simplified Chinese output are built in via OpenCC and can be toggled anytime from the F4 menu.",
      },
      {
        q: 'What if I forget a Teochew reading or find a missing word?',
        a: "While typing in Rime, prefix any Mandarin Pinyin query with a backtick (for example `chao) to reverse-lookup its Teochew Peng'im reading and tone directly in the candidate bar. If a colloquial word, character, or regional reading is missing, you can open a Missing Entry issue on GitHub (no coding required) or submit a pull request to data/characters.tsv or data/phrases.tsv.",
      },
    ],
  },
};
