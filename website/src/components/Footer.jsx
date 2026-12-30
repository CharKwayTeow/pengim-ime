import React from 'react';

const REPO_URL = 'https://github.com/CharKwayTeow/pengim-ime';

export default function Footer({ locale, t }) {
  const isEn = locale === 'en';
  const contribUrl = isEn ? `${REPO_URL}/blob/main/CONTRIBUTING.en.md` : `${REPO_URL}/blob/main/CONTRIBUTING.md`;
  const schemaUrl = isEn ? `${REPO_URL}/blob/main/docs/SCHEMA.en.md` : `${REPO_URL}/blob/main/docs/SCHEMA.md`;

  return (
    <footer className="site-footer">
      <div className="container">
        <div className="footer-grid">
          <div className="footer-col">
            <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 12 }}>
              <span className="seal-mark" style={{ width: 28, height: 28, fontSize: '0.88rem' }} aria-hidden="true">
                潮
              </span>
              <span style={{ fontFamily: 'var(--font-serif)', fontWeight: 700, fontSize: '1.05rem' }}>
                {t.brandName} · pengim-ime
              </span>
            </div>
            <h4>{t.footer.aboutTitle}</h4>
            <p>{t.footer.aboutBody}</p>
          </div>

          <div className="footer-col">
            <h4>{t.footer.sourcesTitle}</h4>
            <ul className="footer-links">
              <li>
                <a href="https://github.com/kahaani/dieghv" target="_blank" rel="noopener noreferrer">
                  kahaani/dieghv (GPL-3.0)
                </a>
              </li>
              <li>
                <a href="https://rime.im/" target="_blank" rel="noopener noreferrer">
                  Rime Input Method Engine
                </a>
              </li>
              <li>
                <a
                  href="https://github.com/Language-Preservation-Community/Teochew-Rime"
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  Language-Preservation-Community/Teochew-Rime (GPL-3.0)
                </a>
              </li>
              <li>
                <a href="https://github.com/hokkien-writing/dataset" target="_blank" rel="noopener noreferrer">
                  hokkien-writing/dataset (MIT)
                </a>
              </li>
              <li>
                <a href="https://github.com/OpenTeochew/rime-teochew" target="_blank" rel="noopener noreferrer">
                  OpenTeochew/rime-teochew (Apache-2.0)
                </a>
              </li>
            </ul>
          </div>

          <div className="footer-col">
            <h4>{t.footer.linksTitle}</h4>
            <ul className="footer-links">
              <li>
                <a href={REPO_URL} target="_blank" rel="noopener noreferrer">
                  {t.footer.linkRepo}
                </a>
              </li>
              <li>
                <a href={contribUrl} target="_blank" rel="noopener noreferrer">
                  {t.footer.linkContrib}
                </a>
              </li>
              <li>
                <a href={schemaUrl} target="_blank" rel="noopener noreferrer">
                  {t.footer.linkSchema}
                </a>
              </li>
              <li>
                <a
                  href={`${REPO_URL}/issues/new?template=missing-entry.yml`}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  {t.footer.linkMissing}
                </a>
              </li>
              <li>
                <a
                  href={`${REPO_URL}/issues/new?template=bug-report.yml`}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  {t.footer.linkBug}
                </a>
              </li>
            </ul>
          </div>
        </div>

        <div className="footer-bottom">
          <span>{t.footer.licenseNote}</span>
          <span style={{ display: 'inline-flex', alignItems: 'center', gap: 14, flexWrap: 'wrap' }}>
            <a
              href="https://doi.org/10.5281/zenodo.25778430"
              target="_blank"
              rel="noopener noreferrer"
            >
              DOI: 10.5281/zenodo.25778430
            </a>
            <a href={`${REPO_URL}/blob/main/LICENSE`} target="_blank" rel="noopener noreferrer">
              LICENSE (GPL-3.0)
            </a>
          </span>
        </div>
      </div>
    </footer>
  );
}
