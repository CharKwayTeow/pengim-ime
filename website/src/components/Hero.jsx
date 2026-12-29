import React, { useState } from 'react';
import { ArrowDownToLine, Keyboard } from 'lucide-react';
import { getAccentName } from '../i18n/translations';
import { formatScript } from '../lib/scriptConvert';

const SPECIMENS = [
  {
    id: 'dieziu',
    trad: '潮州',
    readings: {
      dieziu: 'die⁵ ziu¹',
      suantau: 'dio⁵ ziu¹',
      tenghai: 'die⁵ ziu¹',
      riaupeng: 'dio⁵ ziu¹',
      gekion: 'dio⁵ ziu¹',
      dioion: 'dio⁵ ziu¹',
    },
    highlight: ['dieziu', 'tenghai'],
  },
  {
    id: 'ghv',
    trad: '潮語',
    readings: {
      dieziu: 'die⁵ ghv²',
      suantau: 'dio⁵ ghv²',
      tenghai: 'die⁵ ghv²',
      riaupeng: 'dio⁵ ghv²',
      gekion: 'dio⁵ ghv²',
      dioion: 'dio⁵ ghu²',
    },
    highlight: ['dioion'],
  },
  {
    id: 'tikto',
    trad: '𨑨迌',
    readings: {
      dieziu: 'tik⁴ to⁵',
      suantau: 'tik⁴ to⁵',
      tenghai: 'tik⁴ to⁵',
      riaupeng: 'tik⁴ to⁵',
      gekion: 'tek⁴ to⁵',
      dioion: 'tik⁴ to⁵',
    },
    highlight: ['gekion'],
  },
  {
    id: 'ziahbung',
    trad: '食飯',
    readings: {
      dieziu: 'ziah⁸ bung⁷',
      suantau: 'ziah⁸ bung⁷',
      tenghai: 'ziah⁸ bung⁷',
      riaupeng: 'ziah⁸ bung⁷',
      gekion: 'ziah⁸ bung⁷',
      dioion: 'ziah⁸ bung⁷',
    },
    highlight: [],
  },
];

const ACCENT_IDS = ['dieziu', 'suantau', 'tenghai', 'riaupeng', 'gekion', 'dioion'];

export default function Hero({ locale, t, meta, assetPrefix = './' }) {
  const [specimenIdx, setSpecimenIdx] = useState(0);
  const specimen = SPECIMENS[specimenIdx];
  const script = locale === 'zh-Hans' ? 'simp' : 'trad';

  const totals = meta?.metrics?.totals || {
    unique_chars: 13284,
    unique_phrases: 2803,
    accents: 6,
    rime_schemas: 48,
  };

  return (
    <section id="top" className="hero">
      <div className="container hero-grid">
        <div>
          <h1 className="hero-heading">
            <span className="hero-kicker">{t.hero.kicker}</span>
            <span className="hero-title">{t.hero.title}</span>
          </h1>
          <p className="hero-subtitle">{t.hero.subtitle}</p>

          <div className="hero-actions">
            <a href="#sandbox" id="hero-cta-try" className="btn btn--primary">
              <Keyboard size={18} />
              {t.hero.ctaTry}
            </a>
            <a href="#download" id="hero-cta-download" className="btn btn--secondary">
              <ArrowDownToLine size={18} />
              {t.hero.ctaDownload}
            </a>
          </div>

          <div className="hero-stats">
            <div className="stat-item">
              <span className="stat-value tabular">{totals.unique_chars.toLocaleString('en-US')}</span>
              <span className="stat-label">{t.hero.statChars}</span>
            </div>
            <div className="stat-item">
              <span className="stat-value tabular">{totals.unique_phrases.toLocaleString('en-US')}</span>
              <span className="stat-label">{t.hero.statPhrases}</span>
            </div>
            <div className="stat-item">
              <span className="stat-value tabular">{totals.accents}</span>
              <span className="stat-label">{t.hero.statAccents}</span>
            </div>
            <div className="stat-item">
              <span className="stat-value tabular">{totals.rime_schemas}</span>
              <span className="stat-label">{t.hero.statSchemas}</span>
            </div>
          </div>
        </div>

        <div className="hero-plate">
          <div className="hero-artwork-wrap">
            <img
              src={`${assetPrefix}images/chaozhou-hero.jpg`}
              width="1152"
              height="864"
              alt="Ink wash editorial illustration of Guangji Bridge and tea leaves in Teochew"
              className="hero-artwork"
            />
            <span className="hero-artwork-caption">{t.hero.artworkCaption}</span>
          </div>

          <div className="hero-specimen">
            <div className="specimen-head">
              <span className="specimen-label">{t.hero.specimenLabel}</span>
              <div className="specimen-tabs" role="tablist" aria-label="Specimen words">
                {SPECIMENS.map((item, i) => (
                  <button
                    key={item.id}
                    type="button"
                    role="tab"
                    aria-selected={specimenIdx === i}
                    className={`specimen-tab ${specimenIdx === i ? 'is-active' : ''}`}
                    onClick={() => setSpecimenIdx(i)}
                  >
                    {formatScript(item.trad, script)}
                  </button>
                ))}
              </div>
            </div>

            <div className="specimen-grid">
              {ACCENT_IDS.map((accId) => {
                const isHighlight = specimen.highlight.includes(accId);
                return (
                  <div key={accId} className="specimen-cell">
                    <span className="specimen-cell-name">{getAccentName(accId, locale)}</span>
                    <span className="specimen-cell-code">
                      {isHighlight ? <em>{specimen.readings[accId]}</em> : specimen.readings[accId]}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
