import React, { useState } from 'react';
import { Github, Menu, X } from 'lucide-react';
import { LOCALE_ROUTES, getRelativeLocaleHref } from '../lib/routes';

export default function Header({ locale, setLocale, isNestedRoute = false, t }) {
  const [menuOpen, setMenuOpen] = useState(false);

  const navItems = [
    { href: '#sandbox', label: t.nav.sandbox },
    { href: '#lexicon', label: t.nav.lexicon },
    { href: '#phonology', label: t.nav.phonology },
    { href: '#download', label: t.nav.download },
    { href: '#faq', label: t.nav.faq },
  ];

  const handleLocaleClick = (event, targetLocale) => {
    if (targetLocale === locale) {
      event.preventDefault();
      return;
    }
    // In Vite dev server, separate static locale subdirectories do not exist yet,
    // so toggle in-memory state; in production builds, let the browser follow
    // the real static locale URL (/, /zh-hans/, /en/).
    if (import.meta.env.DEV) {
      event.preventDefault();
      setLocale(targetLocale);
    }
  };

  return (
    <header className="site-header">
      <div className="container header-inner">
        <a href="#top" className="brand" aria-label="pengim-ime home">
          <span className="seal-mark" aria-hidden="true">
            潮
          </span>
          <span className="brand-text">
            <span className="brand-name">{t.brandName}</span>
            <span className="brand-slug">pengim-ime</span>
          </span>
        </a>

        <nav className="nav-links" aria-label="Primary">
          {navItems.map((item) => (
            <a key={item.href} href={item.href} className="nav-link">
              {item.label}
            </a>
          ))}
        </nav>

        <div className="header-actions">
          <nav className="locale-switcher" aria-label="Language switcher">
            {LOCALE_ROUTES.map((loc) => {
              const active = locale === loc.id;
              return (
                <a
                  key={loc.id}
                  id={`locale-btn-${loc.id}`}
                  href={getRelativeLocaleHref(isNestedRoute, loc.id)}
                  hrefLang={loc.hrefLang}
                  lang={loc.htmlLang}
                  className={`locale-btn ${active ? 'is-active' : ''}`}
                  aria-current={active ? 'page' : undefined}
                  onClick={(e) => handleLocaleClick(e, loc.id)}
                >
                  {loc.label}
                </a>
              );
            })}
          </nav>

          <a
            href="https://github.com/CharKwayTeow/pengim-ime"
            target="_blank"
            rel="noopener noreferrer"
            className="icon-link"
            aria-label="GitHub repository"
          >
            <Github size={16} />
            <span className="icon-link-label">GitHub</span>
          </a>

          <button
            type="button"
            className="mobile-menu-btn"
            aria-label="Toggle navigation menu"
            aria-expanded={menuOpen}
            onClick={() => setMenuOpen((prev) => !prev)}
          >
            {menuOpen ? <X size={18} /> : <Menu size={18} />}
          </button>
        </div>
      </div>

      <nav className={`mobile-drawer ${menuOpen ? 'is-open' : ''}`} aria-label="Mobile">
        {navItems.map((item) => (
          <a
            key={item.href}
            href={item.href}
            className="nav-link"
            onClick={() => setMenuOpen(false)}
          >
            {item.label}
          </a>
        ))}
        <a
          href="https://github.com/CharKwayTeow/pengim-ime"
          target="_blank"
          rel="noopener noreferrer"
          className="nav-link"
          style={{ display: 'inline-flex', alignItems: 'center', gap: 7 }}
          onClick={() => setMenuOpen(false)}
        >
          <Github size={15} />
          GitHub (CharKwayTeow/pengim-ime)
        </a>
      </nav>
    </header>
  );
}
