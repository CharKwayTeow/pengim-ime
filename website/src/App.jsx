import React, { useEffect, useState } from 'react';
import Header from './components/Header';
import Hero from './components/Hero';
import TypingSandbox from './components/TypingSandbox';
import LexiconExplorer from './components/LexiconExplorer';
import PhonologyAndMetrics from './components/PhonologyAndMetrics';
import DownloadInstall from './components/DownloadInstall';
import Footer from './components/Footer';
import { T } from './i18n/translations';

function detectInitialLocale() {
  try {
    const saved = localStorage.getItem('pengim_locale');
    if (saved && T[saved]) return saved;
  } catch {
    // Ignore storage errors
  }
  const navLang = (navigator.language || '').toLowerCase();
  if (navLang.startsWith('zh-cn') || navLang.startsWith('zh-sg') || navLang.includes('hans')) {
    return 'zh-Hans';
  }
  if (navLang.startsWith('zh')) {
    return 'zh-Hant';
  }
  return 'zh-Hant';
}

export default function App() {
  const [locale, setLocale] = useState(detectInitialLocale);
  const [meta, setMeta] = useState(null);
  const [lexicon, setLexicon] = useState(null);
  const [lexiconLoading, setLexiconLoading] = useState(true);
  const [loadError, setLoadError] = useState(null);

  const [selectedAccent, setSelectedAccent] = useState('dieziu');
  const [selectedFrontend, setSelectedFrontend] = useState('pengim');
  const [selectedBundle, setSelectedBundle] = useState('dieziu');
  const [sandboxTrigger, setSandboxTrigger] = useState(null);
  const [lexiconExternalSearch, setLexiconExternalSearch] = useState(null);

  const t = T[locale] || T['zh-Hant'];

  useEffect(() => {
    document.documentElement.lang = t.htmlLang;
    document.title = t.siteTitle;
    try {
      localStorage.setItem('pengim_locale', locale);
    } catch {
      // Ignore storage errors
    }
  }, [locale, t]);

  // Load static build-time exported metadata + compact lexicon JSON
  useEffect(() => {
    let cancelled = false;
    async function loadData() {
      try {
        const [metaRes, lexRes] = await Promise.all([
          fetch('./data/meta.json'),
          fetch('./data/lexicon.json'),
        ]);
        if (!metaRes.ok || !lexRes.ok) {
          throw new Error('Failed to fetch lexicon dataset');
        }
        const [metaJson, lexJson] = await Promise.all([metaRes.json(), lexRes.json()]);
        if (!cancelled) {
          setMeta(metaJson);
          setLexicon(lexJson);
          setLexiconLoading(false);
        }
      } catch (err) {
        if (!cancelled) {
          setLoadError(err?.message || 'Dataset unavailable');
          setLexiconLoading(false);
        }
      }
    }
    loadData();
    return () => {
      cancelled = true;
    };
  }, []);

  const handleTryInSandbox = ({ pengim, accentId }) => {
    setSandboxTrigger({ pengim, accentId, ts: Date.now() });
    document.getElementById('sandbox')?.scrollIntoView({ behavior: 'smooth' });
  };

  const handleSelectLayer = (layerCode) => {
    setLexiconExternalSearch({ query: '', layer: layerCode, entryType: 'all', ts: Date.now() });
    document.getElementById('lexicon')?.scrollIntoView({ behavior: 'smooth' });
  };

  const handleDownloadAccent = (accentId) => {
    setSelectedBundle(accentId);
  };

  return (
    <>
      <Header locale={locale} setLocale={setLocale} t={t} />
      <main>
        {loadError && (
          <div className="container" style={{ paddingTop: 16 }}>
            <div className="callout" role="alert">
              <strong>Data Load Notice:</strong> {loadError}
            </div>
          </div>
        )}
        <Hero locale={locale} t={t} meta={meta} />
        <TypingSandbox
          locale={locale}
          t={t}
          meta={meta}
          lexicon={lexicon}
          lexiconLoading={lexiconLoading}
          selectedAccent={selectedAccent}
          setSelectedAccent={setSelectedAccent}
          selectedFrontend={selectedFrontend}
          setSelectedFrontend={setSelectedFrontend}
          externalTrigger={sandboxTrigger}
          onDownloadAccent={handleDownloadAccent}
        />
        <LexiconExplorer
          locale={locale}
          t={t}
          meta={meta}
          lexicon={lexicon}
          lexiconLoading={lexiconLoading}
          externalSearch={lexiconExternalSearch}
          onTryInSandbox={handleTryInSandbox}
        />
        <PhonologyAndMetrics
          locale={locale}
          t={t}
          meta={meta}
          onSelectLayer={handleSelectLayer}
        />
        <DownloadInstall
          locale={locale}
          t={t}
          meta={meta}
          selectedBundle={selectedBundle}
          setSelectedBundle={setSelectedBundle}
        />
      </main>
      <Footer locale={locale} t={t} />
    </>
  );
}
