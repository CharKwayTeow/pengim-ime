import React, { useEffect, useState } from 'react';
import Header from './components/Header';
import Hero from './components/Hero';
import TypingSandbox from './components/TypingSandbox';
import LexiconExplorer from './components/LexiconExplorer';
import PhonologyAndMetrics from './components/PhonologyAndMetrics';
import DownloadInstall from './components/DownloadInstall';
import FaqAndComparison from './components/FaqAndComparison';
import Footer from './components/Footer';
import { T } from './i18n/translations';
import { getAssetPrefix, getLocaleFromPathname, isNestedLocalePathname } from './lib/routes';

export function detectInitialLocale() {
  if (typeof window === 'undefined') {
    return 'zh-Hant';
  }
  const pathLocale = getLocaleFromPathname(window.location.pathname);
  if (pathLocale) return pathLocale;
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
  if (navLang.startsWith('en')) {
    return 'en';
  }
  return 'zh-Hant';
}

export default function App({
  initialLocale,
  initialMeta = null,
  isNestedRoute: isNestedRouteProp,
} = {}) {
  const [locale, setLocale] = useState(() => initialLocale || detectInitialLocale());
  const [meta, setMeta] = useState(initialMeta);
  const [lexicon, setLexicon] = useState(null);
  const [lexiconLoading, setLexiconLoading] = useState(true);
  const [loadError, setLoadError] = useState(null);

  const [selectedAccent, setSelectedAccent] = useState('dieziu');
  const [selectedFrontend, setSelectedFrontend] = useState('pengim');
  const [selectedBundle, setSelectedBundle] = useState('dieziu');
  const [sandboxTrigger, setSandboxTrigger] = useState(null);
  const [lexiconExternalSearch, setLexiconExternalSearch] = useState(null);

  const isNestedRoute =
    typeof isNestedRouteProp === 'boolean'
      ? isNestedRouteProp
      : typeof window !== 'undefined' && isNestedLocalePathname(window.location.pathname);
  const assetPrefix = getAssetPrefix(isNestedRoute);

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

  // Load static build-time exported metadata (if not pre-hydrated) + compact lexicon JSON
  useEffect(() => {
    let cancelled = false;
    async function loadData() {
      try {
        const metaPromise = initialMeta
          ? Promise.resolve(initialMeta)
          : fetch(`${assetPrefix}data/meta.json`).then((res) => {
              if (!res.ok) throw new Error('Failed to fetch metadata');
              return res.json();
            });
        const lexPromise = fetch(`${assetPrefix}data/lexicon.json`).then((res) => {
          if (!res.ok) throw new Error('Failed to fetch lexicon dataset');
          return res.json();
        });
        const [metaJson, lexJson] = await Promise.all([metaPromise, lexPromise]);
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
  }, [assetPrefix, initialMeta]);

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
      <Header locale={locale} setLocale={setLocale} isNestedRoute={isNestedRoute} t={t} />
      <main>
        {loadError && (
          <div className="container" style={{ paddingTop: 16 }}>
            <div className="callout" role="alert">
              <strong>Data Load Notice:</strong> {loadError}
            </div>
          </div>
        )}
        <Hero locale={locale} t={t} meta={meta} assetPrefix={assetPrefix} />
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
        <FaqAndComparison locale={locale} />
      </main>
      <Footer locale={locale} t={t} />
    </>
  );
}
