import React from 'react';
import { createRoot, hydrateRoot } from 'react-dom/client';
import './styles/index.css';
import App, { detectInitialLocale } from './App';
import { getLocaleFromPathname, isNestedLocalePathname } from './lib/routes';

function readInitialMeta() {
  const el = document.getElementById('pengim-initial-meta');
  if (!el || !el.textContent) return null;
  try {
    return JSON.parse(el.textContent);
  } catch {
    return null;
  }
}

const rootEl = document.getElementById('root');
const hasPrerenderedContent = rootEl.hasChildNodes();
const initialMeta = readInitialMeta();
const isNestedRoute = isNestedLocalePathname(window.location.pathname);

// For pre-rendered pages, lock hydration locale strictly to the document's
// pre-rendered lang / URL so React hydration never mismatches.
const initialLocale = hasPrerenderedContent
  ? getLocaleFromPathname(window.location.pathname) || document.documentElement.lang || 'zh-Hant'
  : detectInitialLocale();

const appTree = (
  <React.StrictMode>
    <App
      initialLocale={initialLocale}
      initialMeta={initialMeta}
      isNestedRoute={isNestedRoute}
    />
  </React.StrictMode>
);

if (hasPrerenderedContent) {
  hydrateRoot(rootEl, appTree);
} else {
  createRoot(rootEl).render(appTree);
}
