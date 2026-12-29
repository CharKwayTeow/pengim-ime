import React, { useMemo, useState } from 'react';
import {
  getAccentName,
  getFrontendName,
  LAYER_META,
  TONE_SYSTEM,
} from '../i18n/translations';
import { previewAcrossFrontends } from '../lib/pengimEngine';
import { formatScript } from '../lib/scriptConvert';

const FRONTEND_MATRIX_ROWS = [
  {
    featureHant: '塞音清濁（不 / 普 / 無）',
    featureHans: '塞音清浊（不 / 普 / 无）',
    featureEn: 'Stops (不 / 普 / 無)',
    pengim: 'b / p / bh',
    gd60: 'b / p / bh',
    mtr: 'p / ph / b',
    ggn: 'b / p / bh',
  },
  {
    featureHant: '塞擦音與 /dz/（食 / 草 / 日）',
    featureHans: '塞擦音与 /dz/（食 / 草 / 日）',
    featureEn: 'Affricates & /dz/ (食 / 草 / 日)',
    pengim: 'z / c / r',
    gd60: 'z / c / r',
    mtr: 'ts / tsh / j',
    ggn: 'j / ch / y',
  },
  {
    featureHant: '高央元音 /ɯ/（語 / 汝 / 去）',
    featureHans: '高央元音 /ɯ/（语 / 汝 / 去）',
    featureEn: 'Vowel /ɯ/ (語 / 汝 / 去)',
    pengim: 'v (ghv, lv)',
    gd60: 'e (ghe, le)',
    mtr: 'ur (shortcut v)',
    ggn: 'eu (shortcut v)',
  },
  {
    featureHant: '中前元音 /e/（茶 / 青）',
    featureHans: '中前元音 /e/（茶 / 青）',
    featureEn: 'Vowel /e/ (茶 / 青)',
    pengim: 'e (de, cen)',
    gd60: 'ee / v → ê',
    mtr: 'e (te, tshen)',
    ggn: 'e (de, chen)',
  },
  {
    featureHant: '複元音 au / ao（草 / 好）',
    featureHans: '复元音 au / ao（草 / 好）',
    featureEn: 'Diphthong au / ao (草 / 好)',
    pengim: 'au (fuzzy ao)',
    gd60: 'ao',
    mtr: 'au',
    ggn: 'ao',
  },
  {
    featureHant: '成音節 ng（園 / 門）',
    featureHans: '成音节 ng（园 / 门）',
    featureEn: 'Syllabic ng (園 / 門)',
    pengim: 'ng (hng, mng)',
    gd60: 'en (hen, men)',
    mtr: 'ng (hng, mng)',
    ggn: 'en (hen, men)',
  },
  {
    featureHant: '入聲塞尾（十 / 北 / 食）',
    featureHans: '入声塞尾（十 / 北 / 食）',
    featureEn: 'Checked codas (十 / 北 / 食)',
    pengim: '-p / -k / -h',
    gd60: '-b / -g / -h',
    mtr: '-p / -k / -h',
    ggn: '-p / -k / -h',
  },
  {
    featureHant: '鼻化韻尾（呾 / 鼻）',
    featureHans: '鼻化韵尾（呾 / 鼻）',
    featureEn: 'Nasalization (呾 / 鼻)',
    pengim: '-n (→ ⁿ, opt.)',
    gd60: '-n (opt.)',
    mtr: '-n (→ ⁿ, opt.)',
    ggn: '-n (→ ⁿ, opt.)',
  },
];

const CONVERTER_PRESETS = ['ziah8 bung7', 'ghv2', 'hng5', 'ceng1', 'die5 ziu1', 'tik4 to5'];

const SOURCE_LABELS = {
  dieghv: { 'zh-Hant': 'dieghv 基礎字表', 'zh-Hans': 'dieghv 基础字表', en: 'dieghv (base)' },
  openteochew: { 'zh-Hant': 'OpenTeochew 辭書', 'zh-Hans': 'OpenTeochew 辞书', en: 'OpenTeochew' },
  'hokkien-writing': { 'zh-Hant': '閩語採集詞條', 'zh-Hans': '闽语采集词条', en: 'hokkien-writing' },
  'dieghv-ext': { 'zh-Hant': 'dieghv-ext 補遺', 'zh-Hans': 'dieghv-ext 补遗', en: 'dieghv-ext' },
  community: { 'zh-Hant': '社群考證收錄', 'zh-Hans': '社群考证收录', en: 'community' },
  lpc: { 'zh-Hant': 'Teochew-Rime 考證', 'zh-Hans': 'Teochew-Rime 考证', en: 'Teochew-Rime (LPC)' },
};

export default function PhonologyAndMetrics({ locale, t, meta, onSelectLayer }) {
  const [converterInput, setConverterInput] = useState('ziah8 bung7');
  const frontends = meta?.frontends || [];
  const metrics = meta?.metrics;
  const script = locale === 'zh-Hans' ? 'simp' : 'trad';

  const converterPreviews = useMemo(() => {
    const clean = converterInput.trim().toLowerCase();
    if (!clean || !frontends.length) return [];
    return previewAcrossFrontends(clean, frontends);
  }, [converterInput, frontends]);

  const perAccent = metrics?.per_accent || [];
  const maxAccentReadings = Math.max(1, ...perAccent.map((a) => a.char_readings + a.phrase_readings));

  const sourceTotals = useMemo(() => {
    if (!metrics?.by_source) return [];
    const charsMap = metrics.by_source.characters || {};
    const phrasesMap = metrics.by_source.phrases || {};
    const keys = Array.from(new Set([...Object.keys(charsMap), ...Object.keys(phrasesMap)]));
    return keys
      .map((k) => ({
        id: k,
        chars: charsMap[k] || 0,
        phrases: phrasesMap[k] || 0,
        total: (charsMap[k] || 0) + (phrasesMap[k] || 0),
      }))
      .sort((a, b) => b.total - a.total);
  }, [metrics]);

  const maxSourceTotal = Math.max(1, ...sourceTotals.map((s) => s.total));

  return (
    <section id="phonology" className="section section--alt">
      <div className="container">
        <div className="section-header">
          <div>
            <span className="section-kicker">{t.phonology.kicker}</span>
            <h2 className="section-title">{t.phonology.title}</h2>
            <p className="section-desc">{t.phonology.desc}</p>
          </div>
        </div>

        {/* Live 4-Frontend Converter + Comparison Matrix */}
        <div className="sheet">
          <div className="converter-strip">
            <div style={{ display: 'flex', flexDirection: 'column', gap: 6, flex: '0 1 280px' }}>
              <label htmlFor="phonology-converter-input" className="control-label">
                {t.phonology.converterLabel}
              </label>
              <input
                id="phonology-converter-input"
                type="text"
                className="converter-input"
                value={converterInput}
                onChange={(e) => setConverterInput(e.target.value)}
                placeholder="ziah8 bung7"
                spellCheck="false"
              />
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
                {CONVERTER_PRESETS.map((preset) => (
                  <button
                    key={preset}
                    type="button"
                    className="quick-query-btn mono"
                    style={{ fontSize: '0.74rem' }}
                    onClick={() => setConverterInput(preset)}
                  >
                    {preset}
                  </button>
                ))}
              </div>
            </div>

            <div className="converter-results">
              {converterPreviews.map((p) => (
                <div key={p.id} className="converter-card">
                  <div className="converter-card-name">{getFrontendName(p.id, locale)}</div>
                  <div className="converter-card-val">{p.tonelessKey}</div>
                  <div className="converter-card-comment">{p.comment}</div>
                </div>
              ))}
            </div>
          </div>

          <div className="sheet-section">
            <h3 style={{ fontSize: '1.25rem', marginBottom: 14 }}>{t.phonology.matrixTitle}</h3>
            <div className="table-scroll">
              <table className="editorial-table">
                <thead>
                  <tr>
                    <th>{t.phonology.colFeature}</th>
                    <th>{getFrontendName('pengim', locale)}</th>
                    <th>{getFrontendName('gd60', locale)}</th>
                    <th>{getFrontendName('mtr', locale)}</th>
                    <th>{getFrontendName('ggn', locale)}</th>
                  </tr>
                </thead>
                <tbody>
                  {FRONTEND_MATRIX_ROWS.map((row, idx) => (
                    <tr key={idx}>
                      <td style={{ fontWeight: 500 }}>
                        {locale === 'en'
                          ? row.featureEn
                          : locale === 'zh-Hans'
                          ? row.featureHans
                          : row.featureHant}
                      </td>
                      <td className="mono">{row.pengim}</td>
                      <td className="mono">{row.gd60}</td>
                      <td className="mono">{row.mtr}</td>
                      <td className="mono">{row.ggn}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        {/* 8-Tone System & Reading Strata Layer Tags */}
        <div className="phonology-grid">
          <div className="sheet sheet-section">
            <h3 style={{ fontSize: '1.22rem', marginBottom: 8 }}>{t.phonology.tonesTitle}</h3>
            <p style={{ fontSize: '0.86rem', color: 'var(--ink-secondary)', marginBottom: 16 }}>
              {t.phonology.tonesNote}
            </p>
            <div className="tone-grid">
              {TONE_SYSTEM.map((tone) => (
                <div
                  key={tone.num}
                  className={`tone-card ${tone.checked ? 'is-checked' : ''}`}
                >
                  <div className="tone-num">
                    <span className="tone-digit tabular">{tone.num}</span>
                    <span className="tone-contour">{tone.contour}</span>
                  </div>
                  <div className="tone-name">
                    {locale === 'en'
                      ? tone.nameEn
                      : locale === 'zh-Hans'
                      ? tone.nameHans
                      : tone.nameHant}
                  </div>
                  <div className="tone-example mono">
                    {tone.ex.map((item) => (
                      <div key={item}>{formatScript(item, script)}</div>
                    ))}
                  </div>
                  {tone.checked && (
                    <div style={{ marginTop: 7 }}>
                      <span className="tag tag--accent" style={{ whiteSpace: 'nowrap' }}>
                        {locale === 'en' ? 'Checked' : locale === 'zh-Hans' ? '入声韵尾' : '入聲韻尾'}
                      </span>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>

          <div className="sheet sheet-section">
            <h3 style={{ fontSize: '1.22rem', marginBottom: 8 }}>{t.phonology.layersTitle}</h3>
            <p style={{ fontSize: '0.86rem', color: 'var(--ink-secondary)', marginBottom: 16 }}>
              {t.phonology.layersSubtitle}
            </p>
            <div className="layer-grid">
              {LAYER_META.map((layer) => (
                <button
                  key={layer.code}
                  type="button"
                  className="layer-card"
                  onClick={() => onSelectLayer?.(layer.code)}
                >
                  <div className="layer-card-head">
                    <span className="layer-code">{layer.code}</span>
                    <span className="layer-zh">
                      {locale === 'en'
                        ? layer.en
                        : locale === 'zh-Hans'
                        ? layer.zhHans
                        : layer.zhHant}
                    </span>
                  </div>
                  <div className="layer-desc">
                    {locale === 'en'
                      ? layer.descEn
                      : locale === 'zh-Hans'
                      ? layer.descHans
                      : layer.descHant}
                  </div>
                  <div className="layer-ex">{formatScript(layer.example, script)}</div>
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Lexicon Coverage & Source Provenance Charts */}
        {metrics && (
          <div className="phonology-grid">
            <div className="sheet sheet-section">
              <h3 style={{ fontSize: '1.18rem', marginBottom: 16 }}>
                {t.phonology.metricsAccents}
              </h3>
              <div className="bar-list">
                {perAccent.map((acc) => {
                  const totalReadings = acc.char_readings + acc.phrase_readings;
                  const pct = Math.round((totalReadings / maxAccentReadings) * 100);
                  return (
                    <div key={acc.id} className="bar-row">
                      <span className="bar-label">
                        {getAccentName(acc.id, locale)}{' '}
                        <span className="mono" style={{ color: 'var(--ink-muted)', fontSize: '0.75rem' }}>
                          {acc.id}
                        </span>
                      </span>
                      <div className="bar-track" title={`${totalReadings.toLocaleString('en-US')} ${t.phonology.readingsUnit}`}>
                        <div className="bar-fill" style={{ width: `${pct}%` }} />
                      </div>
                      <span className="bar-val tabular">{totalReadings.toLocaleString('en-US')}</span>
                    </div>
                  );
                })}
              </div>
            </div>

            <div className="sheet sheet-section">
              <h3 style={{ fontSize: '1.18rem', marginBottom: 16 }}>
                {t.phonology.metricsSources}
              </h3>
              <div className="bar-list">
                {sourceTotals.map((src, i) => {
                  const pct = Math.max(3, Math.round((src.total / maxSourceTotal) * 100));
                  const label = SOURCE_LABELS[src.id]?.[locale] || src.id;
                  return (
                    <div key={src.id} className="bar-row">
                      <span className="bar-label" title={src.id}>
                        {label}
                      </span>
                      <div
                        className="bar-track"
                        title={`${src.chars.toLocaleString('en-US')} + ${src.phrases.toLocaleString('en-US')}`}
                      >
                        <div
                          className={`bar-fill ${
                            i === 0 ? '' : i === 1 ? 'bar-fill--celadon' : 'bar-fill--ochre'
                          }`}
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                      <span className="bar-val tabular">{src.total.toLocaleString('en-US')}</span>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
