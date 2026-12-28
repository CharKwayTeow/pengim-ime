import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  ArrowDownToLine,
  Check,
  ChevronLeft,
  ChevronRight,
  Copy,
  Loader2,
  Trash2,
} from 'lucide-react';
import { getAccentName, getFrontendName } from '../i18n/translations';
import {
  formatPreedit,
  querySandboxCandidates,
  transformReadingForFrontend,
} from '../lib/pengimEngine';
import { formatScript } from '../lib/scriptConvert';

const PAGE_SIZE = 7;

// Everyday Teochew examples whose canonical readings adapt dynamically to active accent & frontend
const SANDBOX_EXAMPLES = [
  {
    trad: '食飯',
    gloss: { 'zh-Hant': '吃飯', 'zh-Hans': '吃饭', en: 'eat a meal' },
    pengimByAccent: { default: 'ziah8 bung7' },
  },
  {
    trad: '食茶',
    gloss: { 'zh-Hant': '喝工夫茶', 'zh-Hans': '喝工夫茶', en: 'drink tea' },
    pengimByAccent: { default: 'ziah8 de5' },
  },
  {
    trad: '家己人',
    gloss: { 'zh-Hant': '自己人／潮汕人', 'zh-Hans': '自己人／潮汕人', en: 'one of us (Teochew)' },
    pengimByAccent: { default: 'ga1 gi7 nang5' },
  },
  {
    trad: '潮州話',
    gloss: { 'zh-Hant': '潮州話', 'zh-Hans': '潮州话', en: 'Teochew language' },
    pengimByAccent: {
      dieziu: 'die5 ziu1 ue7',
      tenghai: 'die5 ziu1 ue7',
      default: 'dio5 ziu1 ue7',
    },
  },
  {
    trad: '𨑨迌',
    gloss: { 'zh-Hant': '玩耍、逛街', 'zh-Hans': '玩耍、逛街', en: 'hang out / play' },
    pengimByAccent: {
      gekion: 'tek4 to5',
      default: 'tik4 to5',
    },
  },
  {
    trad: '呾話',
    gloss: { 'zh-Hant': '說話、聊天', 'zh-Hans': '说话、聊天', en: 'speak / chat' },
    pengimByAccent: { default: 'dan3 ue7' },
  },
];

const FRONTEND_SHORTCUTS = {
  pengim: {
    'zh-Hant': [
      'f 代 ng（如 fa → nga，f → 吳／五）',
      '可省略韻尾鼻化 -n 與喉塞 -h（如 zia bung → 食飯）',
      '相容漢拼習慣 ao=au、ji=zi、qi=ci、xi=si',
      '支援首字母簡拼（如 dz → 潮州、zb → 食飯）',
    ],
    'zh-Hans': [
      'f 代 ng（如 fa → nga，f → 吴／五）',
      '可省略韵尾鼻化 -n 与喉塞 -h（如 zia bung → 食饭）',
      '兼容汉拼习惯 ao=au、ji=zi、qi=ci、xi=si',
      '支持首字母简拼（如 dz → 潮州、zb → 食饭）',
    ],
    en: [
      'Type f as a shortcut for ng (e.g. fa → nga)',
      'Trailing nasal -n and glottal -h may be omitted (zia bung → 食飯)',
      'Pinyin-friendly fuzzy rules: ao=au, ji=zi, qi=ci, xi=si',
      'Initial-letter abbreviations work (dz → 潮州, zb → 食飯)',
    ],
  },
  gd60: {
    'zh-Hant': [
      '字母 ê 用 ee 或 v 輸入（預編輯自動顯示為 ê）',
      '入聲韻尾採 -b / -g / -h（如 zab → 十、ziah → 食）',
      '成音節 ng 拼作 en（如 hen → 園、men → 門）',
      '可用 f 代 ng，並省略尾音 -h / -n',
    ],
    'zh-Hans': [
      '字母 ê 用 ee 或 v 输入（预编辑自动显示为 ê）',
      '入声韵尾采 -b / -g / -h（如 zab → 十、ziah → 食）',
      '成音节 ng 拼作 en（如 hen → 园、men → 门）',
      '可用 f 代 ng，并省略尾音 -h / -n',
    ],
    en: [
      'Type ee or v for ê (automatically renders as ê in preedit)',
      'Checked codas use -b / -g / -h (e.g. zab, ziah)',
      'Syllabic ng is spelled en (hen → 園, men → 門)',
      'Shortcuts f=ng and optional trailing -h / -n supported',
    ],
  },
  mtr: {
    'zh-Hant': [
      '塞音清濁分明：p/ph/b、t/th、k/kh/g、ts/tsh/j',
      '元音 ur（/ɯ/）可用 v 快捷輸入（預編輯顯示 ur）',
      '聲母 ts 可簡按 c，f 可代 ng',
      '支援省略尾音 -h / -n 與首音素簡拼',
    ],
    'zh-Hans': [
      '塞音清浊分明：p/ph/b、t/th、k/kh/g、ts/tsh/j',
      '元音 ur（/ɯ/）可用 v 快捷输入（预编辑显示 ur）',
      '声母 ts 可简按 c，f 可代 ng',
      '支持省略尾音 -h / -n 与首音素简拼',
    ],
    en: [
      'Aspiration & voicing distinction: p/ph/b, t/th, k/kh/g, ts/tsh/j',
      'Vowel ur (/ɯ/) can be typed with shortcut v',
      'Shortcut c for ts and f for ng',
      'Omit trailing -h / -n or use initial abbreviations',
    ],
  },
  ggn: {
    'zh-Hant': [
      '塞擦音與濁擦音採 j / ch / y（如 jiah → 食、yit → 日）',
      '元音 eu（/ɯ/）可用 v 快捷輸入，成音節 ng 寫作 en',
      '相容 zi=ji、qi=chi、xi=si 與 f=ng',
      '支援省略尾音 -h / -n 與首字母簡拼',
    ],
    'zh-Hans': [
      '塞擦音与浊擦音采 j / ch / y（如 jiah → 食、yit → 日）',
      '元音 eu（/ɯ/）可用 v 快捷输入，成音节 ng 写作 en',
      '兼容 zi=ji、qi=chi、xi=si 与 f=ng',
      '支持省略尾音 -h / -n 与首字母简拼',
    ],
    en: [
      'Affricates & /dz/ use j / ch / y (e.g. jiah → 食)',
      'Vowel eu (/ɯ/) accepts shortcut v; syllabic ng is en',
      'Fuzzy zi=ji, qi=chi, xi=si and shortcut f=ng',
      'Optional trailing -h / -n and initial-letter abbreviations',
    ],
  },
};

export default function TypingSandbox({
  locale,
  t,
  meta,
  lexicon,
  lexiconLoading,
  selectedAccent,
  setSelectedAccent,
  selectedFrontend,
  setSelectedFrontend,
  externalTrigger,
  onDownloadAccent,
}) {
  const [withTones, setWithTones] = useState(false);
  const [script, setScript] = useState(locale === 'zh-Hans' ? 'simp' : 'trad');
  const [composedText, setComposedText] = useState('');
  const [buffer, setBuffer] = useState('');
  const [page, setPage] = useState(0);
  const [highlightIdx, setHighlightIdx] = useState(0);
  const [focused, setFocused] = useState(false);
  const [copied, setCopied] = useState(false);
  const [awaitingTonePick, setAwaitingTonePick] = useState(false);
  const inputRef = useRef(null);

  // Sync default script when user switches between zh-Hant and zh-Hans
  useEffect(() => {
    if (locale === 'zh-Hans') setScript('simp');
    else if (locale === 'zh-Hant') setScript('trad');
  }, [locale]);

  const accents = meta?.accents || [];
  const frontends = meta?.frontends || [];
  const activeAccent = useMemo(
    () => accents.find((a) => a.id === selectedAccent) || accents[0],
    [accents, selectedAccent]
  );
  const activeFrontend = useMemo(
    () => frontends.find((f) => f.id === selectedFrontend) || frontends[0],
    [frontends, selectedFrontend]
  );

  // Handle "Try in Sandbox" jump from Lexicon Explorer
  useEffect(() => {
    if (!externalTrigger || !activeFrontend) return;
    const { pengim, accentId } = externalTrigger;
    if (accentId && accentId !== selectedAccent) {
      setSelectedAccent(accentId);
    }
    const tr = transformReadingForFrontend(pengim, activeFrontend);
    setBuffer(withTones ? tr.toneKey : tr.tonelessKey);
    setPage(0);
    setHighlightIdx(0);
    setAwaitingTonePick(false);
    inputRef.current?.focus();
  }, [externalTrigger]); // eslint-disable-line react-hooks/exhaustive-deps

  const schemaId = activeAccent && activeFrontend
    ? `${activeAccent.id}${activeFrontend.suffix}${withTones ? '_tone' : ''}`
    : 'dieziu';

  const preedit = useMemo(
    () => (activeFrontend ? formatPreedit(buffer, activeFrontend) : buffer),
    [buffer, activeFrontend]
  );

  const candidates = useMemo(() => {
    if (!lexicon || !activeAccent || !activeFrontend || !buffer.trim()) return [];
    return querySandboxCandidates(lexicon, activeAccent, activeFrontend, buffer, withTones, 63);
  }, [lexicon, activeAccent, activeFrontend, buffer, withTones]);

  const totalPages = Math.max(1, Math.ceil(candidates.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages - 1);
  const pageCandidates = candidates.slice(safePage * PAGE_SIZE, (safePage + 1) * PAGE_SIZE);

  useEffect(() => {
    setPage(0);
    setHighlightIdx(0);
    setAwaitingTonePick(false);
  }, [buffer, selectedAccent, selectedFrontend, withTones]);

  const commitCandidate = (cand) => {
    if (!cand) return;
    const out = formatScript(cand.entry.text, script);
    setComposedText((prev) => prev + out);
    if (!cand.consumedAll && cand.remainingInput) {
      setBuffer(cand.remainingInput);
    } else {
      setBuffer('');
    }
    setPage(0);
    setHighlightIdx(0);
    setAwaitingTonePick(false);
    inputRef.current?.focus();
  };

  const handleKeyDown = (e) => {
    // Esc clears current composition buffer
    if (e.key === 'Escape' && buffer) {
      e.preventDefault();
      setBuffer('');
      setAwaitingTonePick(false);
      return;
    }

    // Backspace deletes last committed character when composition is empty
    if (e.key === 'Backspace' && !buffer && composedText) {
      e.preventDefault();
      setComposedText((prev) => Array.from(prev).slice(0, -1).join(''));
      return;
    }

    if (!buffer) return;

    // Apostrophe triggers candidate pick in *_tone mode (just like Rime!)
    if (withTones && e.key === "'" && pageCandidates.length > 0) {
      e.preventDefault();
      setAwaitingTonePick(true);
      return;
    }

    // Number keys 1-7 pick candidates in toneless mode, OR after ' in toned mode
    if (/^[1-9]$/.test(e.key) && (!withTones || awaitingTonePick)) {
      const idx = parseInt(e.key, 10) - 1;
      if (idx < pageCandidates.length) {
        e.preventDefault();
        commitCandidate(pageCandidates[idx]);
      } else {
        e.preventDefault();
        setAwaitingTonePick(false);
      }
      return;
    }

    if (awaitingTonePick && e.key !== 'Shift') {
      setAwaitingTonePick(false);
    }

    // Space commits highlighted candidate (or if none, inserts space to separate syllables!)
    if (e.key === ' ') {
      if (pageCandidates.length > 0 && !buffer.endsWith(' ')) {
        // Wait: allow typing space between syllables when user wants multi-syllable?
        // In Rime, Space commits candidate #1! Users can type continuously ('ziahbung')
        // or use "'" / click to segment, OR we let Shift+Space insert syllable separator
        // AND if buffer has no exact multi-syllable match yet? Better: standard Rime Space = commit!
        e.preventDefault();
        commitCandidate(pageCandidates[highlightIdx] || pageCandidates[0]);
      }
      return;
    }

    if (e.key === 'Enter') {
      e.preventDefault();
      if (pageCandidates.length > 0) {
        commitCandidate(pageCandidates[highlightIdx] || pageCandidates[0]);
      } else {
        setComposedText((prev) => prev + buffer);
        setBuffer('');
      }
      return;
    }

    if (e.key === 'ArrowRight' && pageCandidates.length > 0) {
      e.preventDefault();
      if (highlightIdx + 1 < pageCandidates.length) {
        setHighlightIdx(highlightIdx + 1);
      } else if (safePage + 1 < totalPages) {
        setPage(safePage + 1);
        setHighlightIdx(0);
      }
      return;
    }

    if (e.key === 'ArrowLeft' && pageCandidates.length > 0) {
      e.preventDefault();
      if (highlightIdx > 0) {
        setHighlightIdx(highlightIdx - 1);
      } else if (safePage > 0) {
        setPage(safePage - 1);
        setHighlightIdx(PAGE_SIZE - 1);
      }
      return;
    }

    if ((e.key === '=' || e.key === '.') && pageCandidates.length > 0 && safePage + 1 < totalPages) {
      e.preventDefault();
      setPage(safePage + 1);
      setHighlightIdx(0);
      return;
    }

    if ((e.key === '-' || e.key === ',') && pageCandidates.length > 0 && safePage > 0) {
      e.preventDefault();
      setPage(safePage - 1);
      setHighlightIdx(0);
    }
  };

  const handleCopy = async () => {
    if (!composedText) return;
    try {
      await navigator.clipboard.writeText(composedText);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // Fallback ignored in restricted clipboard contexts
    }
  };

  const handleExampleClick = (ex) => {
    if (!activeFrontend) return;
    const canonical = ex.pengimByAccent[selectedAccent] || ex.pengimByAccent.default;
    const tr = transformReadingForFrontend(canonical, activeFrontend);
    setBuffer(withTones ? tr.toneKey : tr.tonelessKey);
    inputRef.current?.focus();
  };

  const mergerSummary = activeAccent?.coda_mergers?.length
    ? activeAccent.coda_mergers.map(([a, b]) => `-${a}→-${b}`).join(' · ')
    : null;

  const activeShortcuts =
    FRONTEND_SHORTCUTS[selectedFrontend]?.[locale] || FRONTEND_SHORTCUTS.pengim.en;

  return (
    <section id="sandbox" className="section section--alt">
      <div className="container">
        <div className="section-header">
          <div>
            <span className="section-kicker">{t.sandbox.kicker}</span>
            <h2 className="section-title">{t.sandbox.title}</h2>
            <p className="section-desc">{t.sandbox.desc}</p>
          </div>
        </div>

        <div className="sheet">
          {/* Controls Toolbar */}
          <div className="sheet-section">
            <div className="sandbox-toolbar">
              <div className="control-group control-group--accent">
                <span className="control-label">{t.sandbox.accentLabel}</span>
                <div className="pill-group" role="group" aria-label={t.sandbox.accentLabel}>
                  {accents.map((acc) => (
                    <button
                      key={acc.id}
                      type="button"
                      id={`sandbox-accent-${acc.id}`}
                      className={`choice-btn ${selectedAccent === acc.id ? 'is-active' : ''}`}
                      onClick={() => setSelectedAccent(acc.id)}
                      aria-pressed={selectedAccent === acc.id}
                    >
                      {getAccentName(acc.id, locale)}
                    </button>
                  ))}
                </div>
              </div>

              <div className="control-group control-group--frontend">
                <span className="control-label">{t.sandbox.frontendLabel}</span>
                <div className="pill-group" role="group" aria-label={t.sandbox.frontendLabel}>
                  {frontends.map((fe) => (
                    <button
                      key={fe.id}
                      type="button"
                      id={`sandbox-frontend-${fe.id}`}
                      className={`choice-btn choice-btn--celadon ${selectedFrontend === fe.id ? 'is-active' : ''}`}
                      onClick={() => setSelectedFrontend(fe.id)}
                      aria-pressed={selectedFrontend === fe.id}
                    >
                      {getFrontendName(fe.id, locale)}
                    </button>
                  ))}
                </div>
              </div>

              <div className="control-group control-group--toggles">
                <span className="control-label">{t.sandbox.modeLabel}</span>
                <div className="pill-group">
                  <button
                    type="button"
                    id="sandbox-tone-toggle"
                    className={`choice-btn choice-btn--vermilion ${withTones ? 'is-active' : ''}`}
                    onClick={() => setWithTones((prev) => !prev)}
                    aria-pressed={withTones}
                  >
                    {withTones ? t.sandbox.withTones : t.sandbox.toneless}
                  </button>
                  <button
                    type="button"
                    id="sandbox-script-toggle"
                    className={`choice-btn ${script === 'simp' ? 'is-active' : ''}`}
                    onClick={() => setScript((prev) => (prev === 'trad' ? 'simp' : 'trad'))}
                    aria-pressed={script === 'simp'}
                  >
                    {script === 'trad' ? t.sandbox.scriptTrad : t.sandbox.scriptSimp}
                  </button>
                </div>
              </div>
            </div>
          </div>

          {/* Schema & Coda Merger Status Strip */}
          <div className="sandbox-meta-bar">
            <div style={{ display: 'flex', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
              <span>{t.sandbox.activeSchema}:</span>
              <span className="schema-tag">{schemaId}</span>
              <span className="merger-note">
                {mergerSummary ? `${t.sandbox.mergerActive} (${mergerSummary})` : t.sandbox.mergerNone}
              </span>
            </div>
            <a
              href="#download"
              className="btn btn--ghost btn--sm"
              onClick={() => onDownloadAccent?.(selectedAccent)}
            >
              <ArrowDownToLine size={14} />
              {t.sandbox.downloadThisAccent}
            </a>
          </div>

          {/* Main Workspace */}
          <div className="sandbox-workspace">
            <div className="sandbox-editor-pane">
              <div className="editor-header">
                <span className="editor-title">{t.sandbox.outputLabel}</span>
                <div className="editor-actions">
                  <button
                    type="button"
                    className="btn btn--ghost btn--sm"
                    onClick={handleCopy}
                    disabled={!composedText}
                  >
                    {copied ? <Check size={14} /> : <Copy size={14} />}
                    {copied ? t.sandbox.copied : t.sandbox.copy}
                  </button>
                  <button
                    type="button"
                    className="btn btn--ghost btn--sm"
                    onClick={() => {
                      setComposedText('');
                      setBuffer('');
                      inputRef.current?.focus();
                    }}
                    disabled={!composedText && !buffer}
                  >
                    <Trash2 size={14} />
                    {t.sandbox.clear}
                  </button>
                </div>
              </div>

              <div
                className={`composed-output ${focused ? 'is-focused' : ''}`}
                onClick={() => inputRef.current?.focus()}
                role="region"
                aria-label={t.sandbox.outputLabel}
              >
                {composedText ? (
                  <span>{composedText}</span>
                ) : !buffer ? (
                  <span className="composed-placeholder">{t.sandbox.placeholder}</span>
                ) : null}
                {buffer && (
                  <span className="composed-preedit-inline" title="Active preedit">
                    {preedit}
                  </span>
                )}
              </div>

              <div className="ime-input-row">
                <div className="ime-input-wrap">
                  <input
                    ref={inputRef}
                    id="sandbox-pengim-input"
                    type="text"
                    className="ime-input"
                    value={buffer}
                    onChange={(e) => setBuffer(e.target.value)}
                    onKeyDown={handleKeyDown}
                    onFocus={() => setFocused(true)}
                    onBlur={() => setFocused(false)}
                    placeholder={
                      withTones
                        ? t.sandbox.inputPlaceholderToned
                        : t.sandbox.inputPlaceholderToneless
                    }
                    autoComplete="off"
                    autoCorrect="off"
                    autoCapitalize="off"
                    spellCheck="false"
                  />
                </div>
              </div>

              {lexiconLoading ? (
                <div className="loading-bar">
                  <Loader2 size={16} className="spin" />
                  <span>{t.sandbox.loading}</span>
                </div>
              ) : (
                <div className="rime-panel" aria-live="polite">
                  <div className="rime-preedit-bar">
                    <div className="rime-preedit-text">
                      <span>{preedit || '—'}</span>
                      {buffer && preedit !== buffer && (
                        <span className="rime-preedit-raw">({buffer})</span>
                      )}
                      {awaitingTonePick && (
                        <span className="schema-tag">1–{pageCandidates.length}</span>
                      )}
                    </div>
                    <div className="rime-page-controls">
                      {candidates.length > 0 && (
                        <>
                          <span className="tabular">
                            {safePage + 1} / {totalPages}
                          </span>
                          <button
                            type="button"
                            className="rime-page-btn"
                            aria-label="Previous page"
                            disabled={safePage === 0}
                            onClick={() => {
                              setPage((p) => Math.max(0, p - 1));
                              setHighlightIdx(0);
                            }}
                          >
                            <ChevronLeft size={14} />
                          </button>
                          <button
                            type="button"
                            className="rime-page-btn"
                            aria-label="Next page"
                            disabled={safePage + 1 >= totalPages}
                            onClick={() => {
                              setPage((p) => Math.min(totalPages - 1, p + 1));
                              setHighlightIdx(0);
                            }}
                          >
                            <ChevronRight size={14} />
                          </button>
                        </>
                      )}
                    </div>
                  </div>

                  <div className="rime-candidates">
                    {!buffer.trim() ? (
                      <span className="rime-empty">{t.sandbox.idlePrompt}</span>
                    ) : pageCandidates.length === 0 ? (
                      <span className="rime-empty">{t.sandbox.noCandidates}</span>
                    ) : (
                      pageCandidates.map((cand, i) => {
                        const displayText = formatScript(cand.entry.text, script);
                        return (
                          <button
                            key={`${cand.entry.text}-${cand.entry.pengim}-${i}`}
                            type="button"
                            className={`rime-cand ${i === highlightIdx ? 'is-highlighted' : ''}`}
                            onMouseEnter={() => setHighlightIdx(i)}
                            onClick={() => commitCandidate(cand)}
                          >
                            <span className="rime-cand-idx">{i + 1}.</span>
                            <span className="rime-cand-text">{displayText}</span>
                            <span className="rime-cand-comment">{cand.entry.comment}</span>
                          </button>
                        );
                      })
                    )}
                  </div>
                </div>
              )}

              <div className="rime-hints">
                <span>
                  <kbd>Space</kbd> / <kbd>Enter</kbd> {t.sandbox.hintSpace}
                </span>
                <span>
                  {withTones ? (
                    <>
                      <kbd>'</kbd> + <kbd>1–7</kbd>
                    </>
                  ) : (
                    <kbd>1–7</kbd>
                  )}{' '}
                  {t.sandbox.hintNums}
                </span>
                <span>
                  <kbd>-</kbd> <kbd>=</kbd> {t.sandbox.hintPage}
                </span>
                <span>
                  <kbd>Esc</kbd> {t.sandbox.hintEsc}
                </span>
              </div>
            </div>

            {/* Right Sidebar: Live Accent/Frontend-Aware Examples + Shortcuts */}
            <aside className="sandbox-side-pane">
              <div>
                <div className="editor-title" style={{ marginBottom: 10 }}>
                  {t.sandbox.tryExamples}
                </div>
                <div className="try-list">
                  {SANDBOX_EXAMPLES.map((ex) => {
                    const canonical =
                      ex.pengimByAccent[selectedAccent] || ex.pengimByAccent.default;
                    const tr = activeFrontend
                      ? transformReadingForFrontend(canonical, activeFrontend)
                      : { tonelessKey: canonical, toneKey: canonical };
                    const keyLabel = withTones ? tr.toneKey : tr.tonelessKey;
                    return (
                      <button
                        key={ex.trad}
                        type="button"
                        className="try-chip"
                        onClick={() => handleExampleClick(ex)}
                      >
                        <span>
                          <span className="try-chip-word">
                            {formatScript(ex.trad, script)}
                          </span>
                          <span className="try-chip-gloss">{ex.gloss[locale]}</span>
                        </span>
                        <span className="try-chip-keys">{keyLabel}</span>
                      </button>
                    );
                  })}
                </div>
              </div>

              <div className="shortcut-box">
                <h4>{t.sandbox.shortcutsTitle}</h4>
                <ul className="shortcut-list">
                  {activeShortcuts.map((item, idx) => (
                    <li key={idx}>{item}</li>
                  ))}
                </ul>
              </div>
            </aside>
          </div>
        </div>
      </div>
    </section>
  );
}
