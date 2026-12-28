import React, { useEffect, useMemo, useState } from 'react';
import { ArrowLeftRight, Keyboard, Loader2, Search, X } from 'lucide-react';
import {
  getAccentName,
  getFrontendName,
  getLayerLabel,
  LAYER_META,
} from '../i18n/translations';
import {
  compareAccents,
  getAllReadingsForHeadword,
  maskHasAccent,
  previewAcrossFrontends,
  searchLexicon,
  transformReadingForFrontend,
} from '../lib/pengimEngine';
import { formatScript } from '../lib/scriptConvert';

const QUICK_QUERIES = ['潮', '語', '骹', '食飯', '𨑨迌', '家己人', 'ziah8', 'ghv'];

export default function LexiconExplorer({
  locale,
  t,
  meta,
  lexicon,
  lexiconLoading,
  externalSearch,
  onTryInSandbox,
}) {
  const [mode, setMode] = useState('search'); // 'search' | 'compare'
  const [query, setQuery] = useState('潮');
  const [entryType, setEntryType] = useState('all');
  const [accentFilter, setAccentFilter] = useState('all');
  const [layerFilter, setLayerFilter] = useState('all');
  const [sourceFilter, setSourceFilter] = useState('all');
  const [selectedHeadword, setSelectedHeadword] = useState({ text: '潮', isPhrase: false });

  // Accent Comparator state
  const [accentA, setAccentA] = useState('dieziu');
  const [accentB, setAccentB] = useState('dioion');
  const [compareType, setCompareType] = useState('all');
  const [compareFilter, setCompareFilter] = useState('');
  const [compareFrontendId, setCompareFrontendId] = useState('pengim');

  const accents = meta?.accents || [];
  const frontends = meta?.frontends || [];
  const script = locale === 'zh-Hans' ? 'simp' : 'trad';

  // React to layer-tag click or jump from Phonology section
  useEffect(() => {
    if (!externalSearch) return;
    setMode('search');
    if (externalSearch.query !== undefined) setQuery(externalSearch.query);
    if (externalSearch.layer !== undefined) setLayerFilter(externalSearch.layer);
    if (externalSearch.entryType !== undefined) setEntryType(externalSearch.entryType);
  }, [externalSearch]);

  const searchResults = useMemo(() => {
    if (!lexicon || !frontends.length) return { totalGroups: 0, groups: [] };
    return searchLexicon(lexicon, frontends, {
      query,
      entryType,
      accentId: accentFilter,
      layer: layerFilter,
      source: sourceFilter,
      limit: 100,
    });
  }, [lexicon, frontends, query, entryType, accentFilter, layerFilter, sourceFilter]);

  // Keep a valid detail selection when search results change
  useEffect(() => {
    if (searchResults.groups.length === 0) return;
    const exists = searchResults.groups.some(
      (g) => g.text === selectedHeadword?.text && g.isPhrase === selectedHeadword?.isPhrase
    );
    if (!exists) {
      setSelectedHeadword({
        text: searchResults.groups[0].text,
        isPhrase: searchResults.groups[0].isPhrase,
      });
    }
  }, [searchResults.groups]); // eslint-disable-line react-hooks/exhaustive-deps

  const detailReadings = useMemo(() => {
    if (!lexicon || !selectedHeadword) return [];
    return getAllReadingsForHeadword(lexicon, selectedHeadword.text, selectedHeadword.isPhrase);
  }, [lexicon, selectedHeadword]);

  // Compute 6-accent pronunciation matrix for the selected headword
  const accentMatrix = useMemo(() => {
    if (!accents.length || !detailReadings.length) return { cells: [], divergent: false };
    const cells = accents.map((acc, idx) => {
      const readings = detailReadings
        .filter((r) => maskHasAccent(r.mask, idx))
        .map((r) => r.pengim);
      const unique = Array.from(new Set(readings));
      return {
        accent: acc,
        readings: unique,
        signature: unique.slice().sort().join('|'),
      };
    });
    const sigs = new Set(cells.map((c) => c.signature));
    // Find majority signature so minority divergent accents get highlighted
    const counts = new Map();
    for (const c of cells) {
      counts.set(c.signature, (counts.get(c.signature) || 0) + 1);
    }
    let majoritySig = '';
    let maxCount = 0;
    for (const [sig, cnt] of counts.entries()) {
      if (cnt > maxCount) {
        maxCount = cnt;
        majoritySig = sig;
      }
    }
    return {
      divergent: sigs.size > 1,
      cells: cells.map((c) => ({
        ...c,
        isMinority: sigs.size > 1 && c.signature !== majoritySig,
      })),
    };
  }, [accents, detailReadings]);

  const compareData = useMemo(() => {
    if (!lexicon || mode !== 'compare') {
      return { totalDiffs: 0, charDiffs: 0, phraseDiffs: 0, diffs: [] };
    }
    return compareAccents(lexicon, accentA, accentB, {
      entryType: compareType,
      filter: compareFilter,
      limit: 120,
    });
  }, [lexicon, mode, accentA, accentB, compareType, compareFilter]);

  const compareFrontend = useMemo(
    () => frontends.find((f) => f.id === compareFrontendId) || frontends[0],
    [frontends, compareFrontendId]
  );

  const sources = lexicon?.sources?.filter(Boolean) || [];

  const renderHeadwordLabel = (tradText) => {
    if (script !== 'simp') return tradText;
    const simp = formatScript(tradText, 'simp');
    return simp === tradText ? tradText : `${simp}（${tradText}）`;
  };

  return (
    <section id="lexicon" className="section">
      <div className="container">
        <div className="section-header">
          <div>
            <span className="section-kicker">{t.lexicon.kicker}</span>
            <h2 className="section-title">{t.lexicon.title}</h2>
            <p className="section-desc">{t.lexicon.desc}</p>
          </div>

          <div className="mode-tabs" role="tablist" aria-label="Lexicon explorer mode">
            <button
              type="button"
              id="lexicon-tab-search"
              role="tab"
              aria-selected={mode === 'search'}
              className={`mode-tab ${mode === 'search' ? 'is-active' : ''}`}
              onClick={() => setMode('search')}
            >
              <Search size={15} />
              {t.lexicon.tabSearch}
            </button>
            <button
              type="button"
              id="lexicon-tab-compare"
              role="tab"
              aria-selected={mode === 'compare'}
              className={`mode-tab ${mode === 'compare' ? 'is-active' : ''}`}
              onClick={() => setMode('compare')}
            >
              <ArrowLeftRight size={15} />
              {t.lexicon.tabCompare}
            </button>
          </div>
        </div>

        <div className="sheet">
          {lexiconLoading ? (
            <div className="sheet-section">
              <div className="loading-bar">
                <Loader2 size={16} className="spin" />
                <span>{t.sandbox.loading}</span>
              </div>
            </div>
          ) : mode === 'search' ? (
            <>
              {/* Search & Filter Controls */}
              <div className="sheet-section search-controls">
                <div className="search-bar-row">
                  <div className="search-input-wrap">
                    <Search size={17} className="search-icon" />
                    <input
                      id="lexicon-search-input"
                      type="text"
                      className="search-input"
                      value={query}
                      onChange={(e) => setQuery(e.target.value)}
                      placeholder={t.lexicon.searchPlaceholder}
                    />
                    {query && (
                      <button
                        type="button"
                        className="search-clear"
                        aria-label="Clear search"
                        onClick={() => setQuery('')}
                      >
                        <X size={16} />
                      </button>
                    )}
                  </div>

                  <select
                    aria-label="Entry type filter"
                    className="filter-select"
                    value={entryType}
                    onChange={(e) => setEntryType(e.target.value)}
                  >
                    <option value="all">{t.lexicon.typeAll}</option>
                    <option value="char">{t.lexicon.typeChar}</option>
                    <option value="phrase">{t.lexicon.typePhrase}</option>
                  </select>

                  <select
                    aria-label="Accent filter"
                    className="filter-select"
                    value={accentFilter}
                    onChange={(e) => setAccentFilter(e.target.value)}
                  >
                    <option value="all">{t.lexicon.allAccents}</option>
                    {accents.map((acc) => (
                      <option key={acc.id} value={acc.id}>
                        {getAccentName(acc.id, locale)} ({acc.id})
                      </option>
                    ))}
                  </select>

                  <select
                    aria-label="Layer filter"
                    className="filter-select"
                    value={layerFilter}
                    onChange={(e) => setLayerFilter(e.target.value)}
                  >
                    <option value="all">{t.lexicon.allLayers}</option>
                    {LAYER_META.map((l) => (
                      <option key={l.code} value={l.code}>
                        {l.code} · {getLayerLabel(l.code, locale)}
                      </option>
                    ))}
                  </select>

                  <select
                    aria-label="Source filter"
                    className="filter-select"
                    value={sourceFilter}
                    onChange={(e) => setSourceFilter(e.target.value)}
                  >
                    <option value="all">{t.lexicon.allSources}</option>
                    {sources.map((src) => (
                      <option key={src} value={src}>
                        {src}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="filter-row">
                  <div className="quick-queries">
                    <span>{t.lexicon.quickLabel}</span>
                    {QUICK_QUERIES.map((q) => (
                      <button
                        key={q}
                        type="button"
                        className="quick-query-btn"
                        onClick={() => {
                          setQuery(q);
                          setLayerFilter('all');
                          setSourceFilter('all');
                        }}
                      >
                        {formatScript(q, script)}
                      </button>
                    ))}
                  </div>
                </div>
              </div>

              {/* Split Results List & Detailed Inspector */}
              <div className="lexicon-split" style={{ borderTop: '1px solid var(--rule)' }}>
                <div className="lexicon-list-pane">
                  <div className="lexicon-list-meta">
                    <span className="tabular">
                      {t.lexicon.resultCount.replace(
                        '{n}',
                        searchResults.totalGroups.toLocaleString()
                      )}
                      {searchResults.totalGroups > 100
                        ? ` ${t.lexicon.showingCap.replace('{cap}', '100')}`
                        : ''}
                    </span>
                  </div>

                  {searchResults.groups.length === 0 ? (
                    <div style={{ padding: '28px 20px', color: 'var(--ink-muted)', fontSize: '0.9rem' }}>
                      {t.lexicon.emptySearch}
                    </div>
                  ) : (
                    searchResults.groups.map((group) => {
                      const isSelected =
                        selectedHeadword?.text === group.text &&
                        selectedHeadword?.isPhrase === group.isPhrase;
                      const uniquePengims = Array.from(
                        new Set(group.readings.map((r) => r.pengim))
                      ).slice(0, 3);
                      const layers = Array.from(
                        new Set(
                          group.readings
                            .flatMap((r) => (r.layer ? r.layer.split(',') : []))
                            .filter(Boolean)
                        )
                      );

                      return (
                        <button
                          key={group.key}
                          type="button"
                          className={`lexicon-row ${isSelected ? 'is-selected' : ''}`}
                          onClick={() =>
                            setSelectedHeadword({
                              text: group.text,
                              isPhrase: group.isPhrase,
                            })
                          }
                        >
                          <div className="lexicon-row-head">
                            <span className="lexicon-headword">
                              {formatScript(group.text, script)}
                            </span>
                            <span className="lexicon-reading">
                              {uniquePengims.join(' / ')}
                            </span>
                          </div>
                          <div className="lexicon-badges">
                            {layers.map((code) => (
                              <span key={code} className="tag tag--layer">
                                {getLayerLabel(code, locale)}
                              </span>
                            ))}
                            <span className="tag tag--source">
                              {group.isPhrase ? t.lexicon.kindPhrase : t.lexicon.kindChar}
                            </span>
                          </div>
                        </button>
                      );
                    })
                  )}
                </div>

                {/* Right Detail Inspector */}
                <div className="lexicon-detail-pane">
                  {!selectedHeadword || detailReadings.length === 0 ? (
                    <p style={{ color: 'var(--ink-muted)', marginTop: 12 }}>
                      {t.lexicon.selectPrompt}
                    </p>
                  ) : (
                    <>
                      <div className="detail-hero">
                        <div>
                          <div className="detail-char">
                            {renderHeadwordLabel(selectedHeadword.text)}
                          </div>
                          <div className="detail-sub">
                            <span className="tag tag--source">
                              {selectedHeadword.isPhrase
                                ? t.lexicon.kindPhrase
                                : t.lexicon.kindChar}
                            </span>
                            <span
                              className={`tag ${
                                accentMatrix.divergent ? 'tag--accent' : 'tag--layer'
                              }`}
                            >
                              {accentMatrix.divergent
                                ? t.lexicon.divergentBadge
                                : t.lexicon.uniformBadge}
                            </span>
                          </div>
                        </div>
                        <button
                          type="button"
                          className="btn btn--secondary btn--sm"
                          onClick={() => {
                            const firstReading = detailReadings[0];
                            if (firstReading) {
                              const firstAccIdx = accents.findIndex((_, idx) =>
                                maskHasAccent(firstReading.mask, idx)
                              );
                              onTryInSandbox?.({
                                pengim: firstReading.pengim,
                                accentId: accents[firstAccIdx]?.id || 'dieziu',
                              });
                            }
                          }}
                        >
                          <Keyboard size={15} />
                          {t.lexicon.tryInSandbox}
                        </button>
                      </div>

                      {/* 6-Accent Pronunciation Matrix */}
                      <div>
                        <div className="editor-title" style={{ marginBottom: 10 }}>
                          {t.lexicon.accentMatrixTitle}
                        </div>
                        <div className="accent-matrix">
                          {accentMatrix.cells.map((cell) => (
                            <div
                              key={cell.accent.id}
                              className={`accent-card ${cell.isMinority ? 'is-divergent' : ''}`}
                            >
                              <div className="accent-card-title">
                                <span>{getAccentName(cell.accent.id, locale)}</span>
                                <span className="mono">{cell.accent.id}</span>
                              </div>
                              <div className="accent-card-readings">
                                {cell.readings.length > 0 ? (
                                  cell.readings.map((p) => <span key={p}>{p}</span>)
                                ) : (
                                  <span style={{ color: 'var(--ink-faint)' }}>—</span>
                                )}
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>

                      {/* 4-Frontend Side-by-Side Table per Canonical Reading */}
                      <div>
                        <div className="editor-title" style={{ marginBottom: 10 }}>
                          {t.lexicon.frontendPreviewTitle}
                        </div>
                        {detailReadings.map((reading, rIdx) => {
                          const previews = previewAcrossFrontends(
                            reading.pengim,
                            frontends,
                            reading.layer
                          );
                          const coveringAccents = accents
                            .filter((_, idx) => maskHasAccent(reading.mask, idx))
                            .map((a) => getAccentName(a.id, locale));
                          const isAllAccents = coveringAccents.length === accents.length;

                          return (
                            <div
                              key={`${reading.pengim}-${rIdx}`}
                              style={{
                                marginBottom: rIdx + 1 < detailReadings.length ? 18 : 0,
                                paddingTop: rIdx > 0 ? 14 : 0,
                                borderTop: rIdx > 0 ? '1px solid var(--rule)' : 'none',
                              }}
                            >
                              <div
                                style={{
                                  display: 'flex',
                                  alignItems: 'center',
                                  flexWrap: 'wrap',
                                  gap: 7,
                                  marginBottom: 8,
                                }}
                              >
                                <span
                                  className="mono"
                                  style={{ fontWeight: 600, color: 'var(--vermilion)' }}
                                >
                                  {reading.pengim}
                                </span>
                                <span className="tag tag--accent">
                                  {isAllAccents
                                    ? t.lexicon.allAccents
                                    : coveringAccents.join(' · ')}
                                </span>
                                {reading.layer &&
                                  reading.layer.split(',').map((code) => (
                                    <span key={code} className="tag tag--layer">
                                      {code} · {getLayerLabel(code, locale)}
                                    </span>
                                  ))}
                                {reading.source && (
                                  <span className="tag tag--source">{reading.source}</span>
                                )}
                                {reading.note && (
                                  <span
                                    style={{
                                      fontSize: '0.82rem',
                                      color: 'var(--ink-secondary)',
                                    }}
                                  >
                                    {formatScript(reading.note, script)}
                                  </span>
                                )}
                              </div>

                              <div className="table-scroll">
                                <table className="editorial-table">
                                  <thead>
                                    <tr>
                                      <th>{t.lexicon.colFrontend}</th>
                                      <th>{t.lexicon.colToneless}</th>
                                      <th>{t.lexicon.colToned}</th>
                                      <th>{t.lexicon.colComment}</th>
                                    </tr>
                                  </thead>
                                  <tbody>
                                    {previews.map((p) => (
                                      <tr key={p.id}>
                                        <td>{getFrontendName(p.id, locale)}</td>
                                        <td className="mono">{p.tonelessKey}</td>
                                        <td className="mono">{p.toneKey}</td>
                                        <td className="mono" style={{ color: 'var(--celadon)' }}>
                                          {p.comment}
                                        </td>
                                      </tr>
                                    ))}
                                  </tbody>
                                </table>
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    </>
                  )}
                </div>
              </div>
            </>
          ) : (
            /* Mode B: 6-Accent Phonological Diff Comparator */
            <div className="sheet-section" style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
              <p style={{ color: 'var(--ink-secondary)', fontSize: '0.92rem' }}>
                {t.lexicon.compareDesc}
              </p>

              <div className="compare-bar">
                <select
                  id="compare-accent-a"
                  aria-label="First accent"
                  className="filter-select"
                  value={accentA}
                  onChange={(e) => setAccentA(e.target.value)}
                >
                  {accents.map((acc) => (
                    <option key={acc.id} value={acc.id}>
                      {getAccentName(acc.id, locale)} ({acc.id})
                    </option>
                  ))}
                </select>

                <span className="compare-vs">vs.</span>

                <select
                  id="compare-accent-b"
                  aria-label="Second accent"
                  className="filter-select"
                  value={accentB}
                  onChange={(e) => setAccentB(e.target.value)}
                >
                  {accents.map((acc) => (
                    <option key={acc.id} value={acc.id}>
                      {getAccentName(acc.id, locale)} ({acc.id})
                    </option>
                  ))}
                </select>

                <select
                  aria-label="Entry type"
                  className="filter-select"
                  value={compareType}
                  onChange={(e) => setCompareType(e.target.value)}
                >
                  <option value="all">{t.lexicon.typeAll}</option>
                  <option value="char">{t.lexicon.typeChar}</option>
                  <option value="phrase">{t.lexicon.typePhrase}</option>
                </select>

                <select
                  aria-label="Display romanization"
                  className="filter-select"
                  value={compareFrontendId}
                  onChange={(e) => setCompareFrontendId(e.target.value)}
                >
                  {frontends.map((fe) => (
                    <option key={fe.id} value={fe.id}>
                      {getFrontendName(fe.id, locale)}
                    </option>
                  ))}
                </select>

                <div className="search-input-wrap" style={{ minWidth: 200 }}>
                  <Search size={16} className="search-icon" />
                  <input
                    type="text"
                    className="search-input"
                    style={{ paddingTop: 9, paddingBottom: 9 }}
                    value={compareFilter}
                    onChange={(e) => setCompareFilter(e.target.value)}
                    placeholder={t.lexicon.compareFilterPlaceholder}
                  />
                </div>
              </div>

              {accentA === accentB ? (
                <div className="callout">{t.lexicon.sameAccentWarn}</div>
              ) : (
                <>
                  <div className="compare-summary">
                    <span className="tabular">
                      {t.lexicon.compareFound
                        .replace('{total}', compareData.totalDiffs.toLocaleString())
                        .replace('{chars}', compareData.charDiffs.toLocaleString())
                        .replace('{phrases}', compareData.phraseDiffs.toLocaleString())}
                    </span>
                    {compareData.totalDiffs > 120 && (
                      <span style={{ color: 'var(--ink-muted)', fontSize: '0.82rem' }}>
                        {t.lexicon.showingCap.replace('{cap}', '120')}
                      </span>
                    )}
                  </div>

                  <div className="table-scroll" style={{ maxHeight: 480, overflowY: 'auto' }}>
                    <table className="editorial-table">
                      <thead>
                        <tr>
                          <th>{t.lexicon.colHeadword}</th>
                          <th>{t.lexicon.colKind}</th>
                          <th>
                            {getAccentName(accentA, locale)} ({accentA})
                          </th>
                          <th>
                            {getAccentName(accentB, locale)} ({accentB})
                          </th>
                        </tr>
                      </thead>
                      <tbody>
                        {compareData.diffs.map((d) => (
                          <tr
                            key={`${d.isPhrase ? 'P' : 'C'}:${d.text}`}
                            style={{ cursor: 'pointer' }}
                            onClick={() => {
                              setMode('search');
                              setQuery(d.text);
                              setSelectedHeadword({ text: d.text, isPhrase: d.isPhrase });
                            }}
                          >
                            <td
                              style={{
                                fontFamily: 'var(--font-serif)',
                                fontSize: '1.18rem',
                                fontWeight: 600,
                              }}
                            >
                              {formatScript(d.text, script)}
                            </td>
                            <td>
                              <span className="tag tag--source">
                                {d.isPhrase ? t.lexicon.kindPhrase : t.lexicon.kindChar}
                              </span>
                            </td>
                            <td>
                              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 5 }}>
                                {d.readingsA.map((p) => {
                                  const disp = compareFrontend
                                    ? transformReadingForFrontend(p, compareFrontend).comment
                                    : p;
                                  return (
                                    <span key={p} className="diff-pill diff-pill--a">
                                      {disp}
                                    </span>
                                  );
                                })}
                              </div>
                            </td>
                            <td>
                              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 5 }}>
                                {d.readingsB.map((p) => {
                                  const disp = compareFrontend
                                    ? transformReadingForFrontend(p, compareFrontend).comment
                                    : p;
                                  return (
                                    <span key={p} className="diff-pill diff-pill--b">
                                      {disp}
                                    </span>
                                  );
                                })}
                              </div>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </>
              )}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
