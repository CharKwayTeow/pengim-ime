import React from 'react';
import { ExternalLink } from 'lucide-react';
import { COMPARISON_PROJECTS, FAQ_COMPARISON } from '../i18n/faqComparison';

export default function FaqAndComparison({ locale }) {
  const data = FAQ_COMPARISON[locale] || FAQ_COMPARISON['zh-Hant'];

  return (
    <section id="faq" className="section section--alt">
      <div className="container">
        <div className="section-header">
          <div>
            <span className="section-kicker">{data.kicker}</span>
            <h2 className="section-title">{data.title}</h2>
            <p className="section-desc">{data.desc}</p>
          </div>
        </div>

        {/* Peer Project Comparison Table */}
        <div className="sheet sheet-section" style={{ marginBottom: 32 }}>
          <h3 style={{ fontSize: '1.25rem', marginBottom: 14 }}>{data.comparisonTitle}</h3>
          <div className="table-scroll">
            <table className="editorial-table comparison-table">
              <thead>
                <tr>
                  <th>{data.comparisonColFeature}</th>
                  {COMPARISON_PROJECTS.map((proj) => (
                    <th
                      key={proj.id}
                      className={proj.highlight ? 'comparison-col--highlight' : undefined}
                    >
                      <a
                        href={proj.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="comparison-proj-link"
                      >
                        <span>{proj.name[locale] || proj.name['zh-Hant']}</span>
                        <ExternalLink size={12} aria-hidden="true" />
                      </a>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {data.comparisonRows.map((row, rowIdx) => (
                  <tr key={rowIdx}>
                    <th scope="row" className="comparison-row-label">
                      {row.feature}
                    </th>
                    {row.cells.map((cell, colIdx) => (
                      <td
                        key={colIdx}
                        className={
                          COMPARISON_PROJECTS[colIdx]?.highlight
                            ? 'comparison-col--highlight'
                            : undefined
                        }
                      >
                        {cell}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Always-visible Editorial FAQ Cards (matching FAQPage JSON-LD verbatim) */}
        <div>
          <h3 style={{ fontSize: '1.28rem', marginBottom: 18 }}>{data.faqTitle}</h3>
          <div className="faq-grid">
            {data.faqs.map((item, idx) => (
              <article key={idx} className="faq-card">
                <div className="faq-card-head">
                  <span className="faq-index mono" aria-hidden="true">
                    Q{idx + 1}
                  </span>
                  <h4 className="faq-question">{item.q}</h4>
                </div>
                <p className="faq-answer">{item.a}</p>
              </article>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
