#!/usr/bin/env node
/**
 * Build-time static pre-renderer & SEO/GEO asset generator for pengim-ime.
 *
 * 1. Builds the client bundle into website/dist/ via Vite.
 * 2. Builds a temporary SSR bundle of src/entry-server.jsx.
 * 3. Pre-renders full semantic HTML for all 3 locale entry URLs:
 *      - dist/index.html          (zh-Hant — Traditional Chinese, default)
 *      - dist/zh-hans/index.html  (zh-Hans — Simplified Chinese)
 *      - dist/en/index.html       (en      — English)
 *    with localized <title>, meta description, canonical, hreflang alternates,
 *    Open Graph + Twitter Card tags, JSON-LD (@graph: WebSite, SoftwareApplication,
 *    Dataset), and embedded build-time meta JSON for zero-mismatch hydration.
 * 4. Emits dist/sitemap.xml (with xhtml:link hreflang alternates) and dist/llms.txt.
 */

import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { LOCALE_ROUTES, REPO_URL, SITE_URL, getCanonicalUrl } from '../src/lib/routes.js';
import { COMPARISON_PROJECTS, FAQ_COMPARISON } from '../src/i18n/faqComparison.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const WEBSITE_DIR = path.resolve(__dirname, '..');
const DIST_DIR = path.join(WEBSITE_DIR, 'dist');
const SSR_DIR = path.join(WEBSITE_DIR, '.ssr-temp');
const META_PATH = path.join(WEBSITE_DIR, 'public', 'data', 'meta.json');

function runVite(args) {
  const viteBin = path.join(WEBSITE_DIR, 'node_modules', '.bin', 'vite');
  execFileSync(viteBin, args, {
    cwd: WEBSITE_DIR,
    stdio: 'inherit',
    env: process.env,
  });
}

function escapeHtmlAttr(value) {
  return String(value)
    .replace(/&/g, '&amp;')
    .replace(/"/g, '&quot;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
}

function escapeHtmlText(value) {
  return String(value)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
}

function safeJsonForScript(obj) {
  return JSON.stringify(obj).replace(/</g, '\\u003c').replace(/-->/g, '--\\>');
}

function buildJsonLd(route, copy, meta, siteUrl) {
  const canonicalUrl = getCanonicalUrl(route.id, siteUrl);
  const ogImageUrl = `${siteUrl}/images/og-card.png`;
  const version = meta?.version || 'v0.1.0';
  const totals = meta?.metrics?.totals || {
    unique_chars: 13284,
    unique_phrases: 2803,
    accents: 6,
    rime_schemas: 48,
    canonical_char_rows: 21579,
    canonical_phrase_rows: 4039,
  };

  const graph = [
    {
      '@type': 'WebSite',
      '@id': `${siteUrl}/#website`,
      url: `${siteUrl}/`,
      name: 'pengim-ime (潮拼輸入法)',
      alternateName: ['潮拼輸入法', '潮拼输入法', "Teochew Peng'im IME"],
      inLanguage: ['zh-Hant', 'zh-Hans', 'en'],
      description: copy.metaDescription,
    },
    {
      '@type': 'SoftwareApplication',
      '@id': `${siteUrl}/#software`,
      name: 'pengim-ime (潮拼輸入法)',
      alternateName: [
        '潮拼輸入法',
        '潮拼输入法',
        '潮州話拼音輸入法',
        '潮州话拼音输入法',
        '潮汕话输入法',
        "Teochew Peng'im IME",
      ],
      description: copy.metaDescription,
      url: canonicalUrl,
      image: ogImageUrl,
      applicationCategory: 'UtilitiesApplication',
      operatingSystem: 'Windows, macOS, Linux, Android, iOS, Web',
      softwareVersion: version,
      isAccessibleForFree: true,
      license: 'https://www.gnu.org/licenses/gpl-3.0.html',
      inLanguage: ['zh-Hant', 'zh-Hans', 'en'],
      downloadUrl: `${REPO_URL}/releases/latest`,
      codeRepository: REPO_URL,
      offers: {
        '@type': 'Offer',
        price: '0',
        priceCurrency: 'USD',
      },
      keywords:
        "Teochew, Peng'im, 潮州話, 潮州话, 潮汕话, 潮拼, Rime, IME, input method, Gaginang, Swatow, Tenghai, Jaopeng, Kityang, Teoyeo, dieghv",
    },
    {
      '@type': 'Dataset',
      '@id': `${siteUrl}/#lexicon-dataset`,
      name: "pengim-ime Canonical 6-Accent Teochew Peng'im Lexicon",
      alternateName: ['潮拼輸入法六口音統一詞庫', '潮拼输入法六口音统一词库'],
      description: `Canonical TSV lexicon covering ${totals.unique_chars.toLocaleString('en-US')} unique characters (${totals.canonical_char_rows.toLocaleString('en-US')} readings) and ${totals.unique_phrases.toLocaleString('en-US')} Teochew phrases (${totals.canonical_phrase_rows.toLocaleString('en-US')} readings) across 6 regional Chaoshan accents (Teochew, Swatow, Tenghai, Jaopeng, Kityang, Teoyeo) with reading-layer and source annotations.`,
      url: `${siteUrl}/#lexicon`,
      identifier: 'https://doi.org/10.5281/zenodo.25778430',
      sameAs: [REPO_URL, 'https://doi.org/10.5281/zenodo.25778430'],
      version,
      license: 'https://www.gnu.org/licenses/gpl-3.0.html',
      isAccessibleForFree: true,
      inLanguage: ['nan', 'zh-Hant', 'zh-Hans', 'en'],
      distribution: [
        {
          '@type': 'DataDownload',
          encodingFormat: 'text/tab-separated-values',
          contentUrl: `${REPO_URL}/blob/main/data/characters.tsv`,
          name: 'characters.tsv (Canonical Teochew Single-Character Lexicon)',
        },
        {
          '@type': 'DataDownload',
          encodingFormat: 'text/tab-separated-values',
          contentUrl: `${REPO_URL}/blob/main/data/phrases.tsv`,
          name: 'phrases.tsv (Canonical Teochew Phrase Lexicon)',
        },
      ],
    },
  ];

  const faqData = FAQ_COMPARISON[route.id] || FAQ_COMPARISON['zh-Hant'];
  if (faqData?.faqs?.length) {
    graph.push({
      '@type': 'FAQPage',
      '@id': `${canonicalUrl}#faq`,
      inLanguage: route.htmlLang,
      mainEntity: faqData.faqs.map((item) => ({
        '@type': 'Question',
        name: item.q,
        acceptedAnswer: {
          '@type': 'Answer',
          text: item.a,
        },
      })),
    });
  }

  return {
    '@context': 'https://schema.org',
    '@graph': graph,
  };
}

function buildSeoHeadTags(route, copy, meta, siteUrl) {
  const canonicalUrl = getCanonicalUrl(route.id, siteUrl);
  const ogImageUrl = `${siteUrl}/images/og-card.png`;
  const alternateLinks = LOCALE_ROUTES.map(
    (loc) =>
      `    <link rel="alternate" hreflang="${loc.hrefLang}" href="${escapeHtmlAttr(
        getCanonicalUrl(loc.id, siteUrl)
      )}" />`
  );
  alternateLinks.push(
    `    <link rel="alternate" hreflang="x-default" href="${escapeHtmlAttr(
      getCanonicalUrl('zh-Hant', siteUrl)
    )}" />`
  );

  const ogAlternateLocales = LOCALE_ROUTES.filter((loc) => loc.id !== route.id).map(
    (loc) => `    <meta property="og:locale:alternate" content="${loc.ogLocale}" />`
  );

  const jsonLd = buildJsonLd(route, copy, meta, siteUrl);

  return [
    `    <meta name="description" content="${escapeHtmlAttr(copy.metaDescription)}" />`,
    `    <meta name="robots" content="index, follow" />`,
    `    <link rel="canonical" href="${escapeHtmlAttr(canonicalUrl)}" />`,
    ...alternateLinks,
    `    <meta property="og:site_name" content="pengim-ime · 潮拼輸入法" />`,
    `    <meta property="og:type" content="website" />`,
    `    <meta property="og:url" content="${escapeHtmlAttr(canonicalUrl)}" />`,
    `    <meta property="og:locale" content="${route.ogLocale}" />`,
    ...ogAlternateLocales,
    `    <meta property="og:title" content="${escapeHtmlAttr(copy.ogTitle)}" />`,
    `    <meta property="og:description" content="${escapeHtmlAttr(copy.ogDescription)}" />`,
    `    <meta property="og:image" content="${escapeHtmlAttr(ogImageUrl)}" />`,
    `    <meta property="og:image:type" content="image/png" />`,
    `    <meta property="og:image:width" content="1200" />`,
    `    <meta property="og:image:height" content="630" />`,
    `    <meta property="og:image:alt" content="${escapeHtmlAttr(copy.ogImageAlt)}" />`,
    `    <meta name="twitter:card" content="summary_large_image" />`,
    `    <meta name="twitter:title" content="${escapeHtmlAttr(copy.ogTitle)}" />`,
    `    <meta name="twitter:description" content="${escapeHtmlAttr(copy.ogDescription)}" />`,
    `    <meta name="twitter:image" content="${escapeHtmlAttr(ogImageUrl)}" />`,
    `    <meta name="twitter:image:alt" content="${escapeHtmlAttr(copy.ogImageAlt)}" />`,
    `    <script type="application/ld+json">${safeJsonForScript(jsonLd)}</script>`,
  ].join('\n');
}

function rewriteRelativeHeadAssetPaths(html, isNestedRoute) {
  if (!isNestedRoute) return html;
  return html
    .replace(/(href|src)="\.\/assets\//g, '$1="../assets/')
    .replace(/(href|src)="\.\/favicon\.svg"/g, '$1="../favicon.svg"');
}

function buildSitemapXml(siteUrl) {
  const today = new Date().toISOString().slice(0, 10);
  const alternates = [
    ...LOCALE_ROUTES.map(
      (loc) =>
        `    <xhtml:link rel="alternate" hreflang="${loc.hrefLang}" href="${getCanonicalUrl(
          loc.id,
          siteUrl
        )}" />`
    ),
    `    <xhtml:link rel="alternate" hreflang="x-default" href="${getCanonicalUrl(
      'zh-Hant',
      siteUrl
    )}" />`,
  ].join('\n');

  const urls = LOCALE_ROUTES.map((loc) => {
    const url = getCanonicalUrl(loc.id, siteUrl);
    return [
      '  <url>',
      `    <loc>${url}</loc>`,
      `    <lastmod>${today}</lastmod>`,
      '    <changefreq>weekly</changefreq>',
      `    <priority>${loc.slug ? '0.9' : '1.0'}</priority>`,
      alternates,
      '  </url>',
    ].join('\n');
  }).join('\n');

  return [
    '<?xml version="1.0" encoding="UTF-8"?>',
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"',
    '        xmlns:xhtml="http://www.w3.org/1999/xhtml">',
    urls,
    '</urlset>',
    '',
  ].join('\n');
}

function buildLlmsTxt(meta, siteUrl) {
  const version = meta?.version || 'v0.1.0';
  const totals = meta?.metrics?.totals || {
    unique_chars: 13284,
    unique_phrases: 2803,
    accents: 6,
    rime_schemas: 48,
    canonical_char_rows: 21579,
    canonical_phrase_rows: 4039,
  };
  const perAccent = meta?.metrics?.per_accent || [];

  const accentLines = perAccent.length
    ? perAccent.map(
        (a) =>
          `- **${a.zh_name} (${a.en_name}, \`${a.id}\`)**: ${a.unique_chars.toLocaleString(
            'en-US'
          )} characters (${a.char_readings.toLocaleString(
            'en-US'
          )} readings), ${a.unique_phrases.toLocaleString('en-US')} phrases`
      )
    : [
        '- **潮州 (Teochew, `dieziu`)**',
        '- **汕頭 (Swatow, `suantau`)**',
        '- **澄海 (Tenghai, `tenghai`)**',
        '- **饒平 (Jaopeng, `riaupeng`)**',
        '- **揭陽 (Kityang, `gekion`)**',
        '- **潮陽 (Teoyeo, `dioion`)**',
      ];

  return [
    '# pengim-ime (潮拼輸入法 / 潮拼输入法)',
    '',
    `> Open-source, multi-accent Teochew Peng'im (潮州話／潮汕話拼音) unified lexicon and Rime input method (IME) covering ${totals.accents} regional Chaoshan accents, 4 romanization frontends, and ${totals.rime_schemas} Rime schemas for Windows, macOS, Linux, Android, iOS, and live browser typing. Maintained GPL-3.0 continuation forked from kahaani/dieghv.`,
    '',
    '## Key Links',
    '',
    `- [Live Typing Sandbox & Lexicon Explorer (Traditional Chinese)](${siteUrl}/): Browser-based Teochew typing sandbox, lexicon lookup, 6-accent phonological diff, and installation guides.`,
    `- [Live Typing Sandbox & Lexicon Explorer (Simplified Chinese)](${siteUrl}/zh-hans/): Simplified Chinese interface for Mainland China / Chaoshan users.`,
    `- [Live Typing Sandbox & Lexicon Explorer (English)](${siteUrl}/en/): English interface for overseas Teochew speakers and linguists.`,
    `- [GitHub Repository](${REPO_URL}): Canonical TSV lexicon, zero-dependency Python build/validation scripts, and Rime schema compiler.`,
    `- [GitHub Releases (${version})](${REPO_URL}/releases): Ready-to-install flat ZIP bundles per accent and all-in-one.`,
    `- [Zenodo Permanent Archive (DOI: 10.5281/zenodo.25778430)](https://doi.org/10.5281/zenodo.25778430): Citable archival snapshot of the software and canonical lexicon.`,
    `- [Multi-Platform Install Guide (English)](${REPO_URL}/blob/main/docs/INSTALL.en.md): Step-by-step setup for Weasel (Windows), Squirrel / Fcitx5-macOS (macOS), Fcitx5-Rime / IBus-Rime (Linux), Fcitx5-Android / Trime (Android), and Hamster / 元書輸入法 (iOS).`,
    `- [Multi-Platform Install Guide (Chinese)](${REPO_URL}/blob/main/docs/INSTALL.md): 中文全平台安裝與部署指南。`,
    `- [Canonical Lexicon & Phonology Spec](${REPO_URL}/blob/main/docs/SCHEMA.en.md): TSV schema, 8-tone checked-coda invariant, reading-layer tags (L/C/B/S/J/H/F/T), and frontend algebra.`,
    '',
    '## Coverage & Metrics',
    '',
    `- Latest release: \`${version}\` (License: GNU GPL-3.0 · Concept DOI: \`10.5281/zenodo.25778430\`)`,
    `- Unique characters: ${totals.unique_chars.toLocaleString('en-US')} (${totals.canonical_char_rows.toLocaleString('en-US')} canonical readings)`,
    `- Unique Teochew phrases: ${totals.unique_phrases.toLocaleString('en-US')} (${totals.canonical_phrase_rows.toLocaleString('en-US')} canonical readings)`,
    `- Generated Rime schemas: ${totals.rime_schemas} (6 accents × 4 frontends × 2 tone modes: toneless default + optional \`*_tone\` with digits 1–8)`,
    '',
    '## Supported Regional Accents (6)',
    '',
    ...accentLines,
    '',
    '## Supported Romanization Frontends (4)',
    '',
    "- **潮語拼音 (`<accent>` / `<accent>_tone`)**: `dieghv` Peng'im (default; uses `v` for /ɯ/, `-p/-k/-h` checked codas).",
    "- **省教潮拼 (`<accent>_60` / `<accent>_60_tone`)**: 1960 Guangdong Provincial Education Department Peng'im (`-b/-g/-h`, `ê`, `ao`).",
    '- **潮語羅馬字 (`<accent>_mtr` / `<accent>_mtr_tone`)**: Modern Teochew Romanization (MTR: `p/ph/b`, `ts/tsh/j`, `ur`).',
    "- **家己人潮拼 (`<accent>_ggn` / `<accent>_ggn_tone`)**: Gaginang Peng'im (`j/ch/y`, `eu`, `ao`).",
    '',
    '## Canonical Open Data Files',
    '',
    `- [data/characters.tsv](${REPO_URL}/blob/main/data/characters.tsv): Unified single-character Teochew pronunciation table.`,
    `- [data/phrases.tsv](${REPO_URL}/blob/main/data/phrases.tsv): Unified multi-character Teochew phrase table.`,
    `- [docs/metrics.json](${REPO_URL}/blob/main/docs/metrics.json): Machine-readable lexicon coverage and provenance metrics.`,
    '',
    '## Comparison with Other Teochew Rime Projects',
    '',
    `| Feature | ${COMPARISON_PROJECTS.map((p) => p.name.en).join(' | ')} |`,
    `| :--- | ${COMPARISON_PROJECTS.map(() => ':---').join(' | ')} |`,
    ...FAQ_COMPARISON.en.comparisonRows.map(
      (row) => `| **${row.feature}** | ${row.cells.join(' | ')} |`
    ),
    '',
    '## Frequently Asked Questions',
    '',
    ...FAQ_COMPARISON.en.faqs.flatMap((item) => [`### ${item.q}`, '', item.a, '']),
  ].join('\n');
}

async function main() {
  if (!fs.existsSync(META_PATH)) {
    throw new Error(
      `Missing ${META_PATH}. Run "python3 scripts/export_web_data.py" before building the website.`
    );
  }
  const meta = JSON.parse(fs.readFileSync(META_PATH, 'utf-8'));

  // 1. Client build
  runVite(['build']);

  // 2. Temporary SSR build for static pre-rendering
  fs.rmSync(SSR_DIR, { recursive: true, force: true });
  runVite(['build', '--ssr', 'src/entry-server.jsx', '--outDir', SSR_DIR]);

  try {
    const ssrEntryPath = path.join(SSR_DIR, 'entry-server.js');
    const { renderPage } = await import(pathToFileURL(ssrEntryPath).href);
    const templateHtml = fs.readFileSync(path.join(DIST_DIR, 'index.html'), 'utf-8');

    const initialMetaScript = `<script id="pengim-initial-meta" type="application/json">${safeJsonForScript(
      meta
    )}</script>`;

    for (const route of LOCALE_ROUTES) {
      const isNestedRoute = Boolean(route.slug);
      const { html: appHtml, copy } = renderPage({
        locale: route.id,
        initialMeta: meta,
        isNestedRoute,
      });

      let pageHtml = templateHtml
        .replace(/<html lang="[^"]*">/, `<html lang="${route.htmlLang}">`)
        .replace(/<title>[\s\S]*?<\/title>/, `<title>${escapeHtmlText(copy.siteTitle)}</title>`)
        .replace('    <!--SEO_HEAD-->', buildSeoHeadTags(route, copy, meta, SITE_URL))
        .replace('<!--APP_HTML-->', appHtml)
        .replace('<!--INITIAL_META-->', initialMetaScript);

      pageHtml = rewriteRelativeHeadAssetPaths(pageHtml, isNestedRoute);

      const outPath = isNestedRoute
        ? path.join(DIST_DIR, route.slug, 'index.html')
        : path.join(DIST_DIR, 'index.html');
      fs.mkdirSync(path.dirname(outPath), { recursive: true });
      fs.writeFileSync(outPath, pageHtml, 'utf-8');
      console.log(
        `Pre-rendered ${path.relative(WEBSITE_DIR, outPath)} (${(
          Buffer.byteLength(pageHtml, 'utf-8') / 1024
        ).toFixed(1)} KB)`
      );
    }

    const sitemapPath = path.join(DIST_DIR, 'sitemap.xml');
    fs.writeFileSync(sitemapPath, buildSitemapXml(SITE_URL), 'utf-8');
    console.log(`Generated ${path.relative(WEBSITE_DIR, sitemapPath)}`);

    const llmsPath = path.join(DIST_DIR, 'llms.txt');
    fs.writeFileSync(llmsPath, buildLlmsTxt(meta, SITE_URL), 'utf-8');
    console.log(`Generated ${path.relative(WEBSITE_DIR, llmsPath)}`);
  } finally {
    fs.rmSync(SSR_DIR, { recursive: true, force: true });
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
