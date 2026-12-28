import React, { useState } from 'react';
import { Github, Menu, X } from 'lucide-react';

const LOCALES = [
  { id: 'zh-Hant', label: '繁體' },
  { id: 'zh-Hans', label: '简体' },
  { id: 'en', label: 'EN' },
];

export default function Header({ locale, setLocale, t }) {
  const [menuOpen, setMenuOpen] = useState(false);

  const navItems = [
    { href: '#sandbox', label: t.nav.sandbox },
    { href: '#lexicon', label: t.nav.lexicon },
    { href: '#phonology', label: t.nav.phonology },
    { href: '#download', label: t.nav.download },
  ];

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
          <div className="locale-switcher" role="group" aria-label="Language switcher">
            {LOCALES.map((loc) => (
              <button
                key={loc.id}
                type="button"
                id={`locale-btn-${loc.id}`}
                className={`locale-btn ${locale === loc.id ? 'is-active' : ''}`}
                onClick={() => setLocale(loc.id)}
                aria-pressed={locale === loc.id}
              >
                {loc.label}
              </button>
            ))}
          </div>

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
