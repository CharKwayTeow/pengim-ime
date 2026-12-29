/**
 * Canonical URLs, locale routes, and path helpers shared by client hydration,
 * dev mode, and build-time static pre-rendering.
 */

export const SITE_URL = (
  (typeof import.meta !== 'undefined' && import.meta.env?.VITE_SITE_URL) ||
  (typeof process !== 'undefined' && process.env?.VITE_SITE_URL) ||
  'https://charkwayteow.github.io/pengim-ime'
).replace(/\/+$/, '');

export const REPO_URL = 'https://github.com/CharKwayTeow/pengim-ime';

export const LOCALE_ROUTES = [
  {
    id: 'zh-Hant',
    slug: '',
    path: '/',
    htmlLang: 'zh-Hant',
    hrefLang: 'zh-Hant',
    ogLocale: 'zh_TW',
    label: '繁體',
  },
  {
    id: 'zh-Hans',
    slug: 'zh-hans',
    path: '/zh-hans/',
    htmlLang: 'zh-Hans',
    hrefLang: 'zh-Hans',
    ogLocale: 'zh_CN',
    label: '简体',
  },
  {
    id: 'en',
    slug: 'en',
    path: '/en/',
    htmlLang: 'en',
    hrefLang: 'en',
    ogLocale: 'en_US',
    label: 'EN',
  },
];

export const LOCALE_ROUTE_MAP = Object.fromEntries(
  LOCALE_ROUTES.map((route) => [route.id, route])
);

export function getRouteForLocale(locale) {
  return LOCALE_ROUTE_MAP[locale] || LOCALE_ROUTE_MAP['zh-Hant'];
}

export function getCanonicalUrl(locale, siteUrl = SITE_URL) {
  const base = siteUrl.replace(/\/+$/, '');
  const route = getRouteForLocale(locale);
  return route.slug ? `${base}/${route.slug}/` : `${base}/`;
}

/**
 * Determine whether a browser pathname is currently under one of the nested
 * locale subdirectories (/zh-hans/ or /en/). Works on both subpath hosting
 * (/pengim-ime/en/) and root custom-domain hosting (/en/).
 */
export function getLocaleFromPathname(pathname = '/') {
  const clean = pathname.replace(/\/index\.html$/i, '').replace(/\/+$/, '');
  if (/(?:^|\/)en$/i.test(clean)) return 'en';
  if (/(?:^|\/)zh-hans$/i.test(clean)) return 'zh-Hans';
  return null;
}

export function isNestedLocalePathname(pathname = '/') {
  return getLocaleFromPathname(pathname) !== null;
}

/**
 * Relative prefix to static root assets (images/, data/, favicon.svg).
 */
export function getAssetPrefix(isNestedRoute) {
  return isNestedRoute ? '../' : './';
}

/**
 * Relative navigation href between locale entry pages. Works seamlessly under
 * GitHub Pages subpaths (/pengim-ime/) and custom domains (/).
 */
export function getRelativeLocaleHref(isNestedRoute, targetLocale) {
  const target = getRouteForLocale(targetLocale);
  const prefix = isNestedRoute ? '../' : './';
  return target.slug ? `${prefix}${target.slug}/` : prefix;
}
