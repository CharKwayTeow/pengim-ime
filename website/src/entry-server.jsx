import React from 'react';
import { renderToString } from 'react-dom/server';
import App from './App';
import { T } from './i18n/translations';

export function renderPage({ locale, initialMeta, isNestedRoute }) {
  const html = renderToString(
    <React.StrictMode>
      <App
        initialLocale={locale}
        initialMeta={initialMeta}
        isNestedRoute={isNestedRoute}
      />
    </React.StrictMode>
  );
  return {
    html,
    copy: T[locale] || T['zh-Hant'],
  };
}
