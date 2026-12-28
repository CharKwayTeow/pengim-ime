/**
 * Rime-faithful Teochew Peng'im algebra, preview, typing sandbox, search,
 * and 6-accent comparison engine.
 *
 * Mirrors scripts/build.py and scripts/lookup.py directly from config/accents.json
 * and config/frontends.json exported into public/data/meta.json + lexicon.json.
 */

import { toTraditional } from './scriptConvert';

const RULE_CACHE = new Map();

function compileRegex(pattern) {
  if (RULE_CACHE.has(pattern)) {
    return RULE_CACHE.get(pattern);
  }
  // Rime's \< matches syllable/word start without treating Unicode letters like ê
  // as non-word characters (avoiding the historical êng -> êen bug).
  const jsPattern = pattern.replace(/\\</g, '(?<=^|[\\s(])');
  const re = new RegExp(jsPattern, 'g');
  RULE_CACHE.set(pattern, re);
  return re;
}

/**
 * Apply a single Rime xform or xlit rule to text.
 */
export function applyRimeRule(text, rule) {
  if (!rule || rule.startsWith('#')) return text;
  const firstSlash = rule.indexOf('/');
  if (firstSlash < 0) return text;
  const op = rule.slice(0, firstSlash);
  const parts = rule.slice(firstSlash + 1).split('/');
  if (parts.length < 2) return text;
  const [pattern, repl] = parts;

  if (op === 'xform') {
    const re = compileRegex(pattern);
    return text.replace(re, repl);
  }
  if (op === 'xlit') {
    const srcChars = Array.from(pattern);
    const dstChars = Array.from(repl);
    const map = new Map();
    for (let i = 0; i < srcChars.length && i < dstChars.length; i++) {
      map.set(srcChars[i], dstChars[i]);
    }
    return Array.from(text)
      .map((ch) => (map.has(ch) ? map.get(ch) : ch))
      .join('');
  }
  return text;
}

export function applyRimeRules(text, rules) {
  let out = text;
  for (const rule of rules || []) {
    out = applyRimeRule(out, rule);
  }
  return out;
}

/**
 * Mirror scripts/build.py:adapt_rule_for_tones — preserves optional trailing tone 1-8
 * on end-anchored xform/derive rules.
 */
export function adaptRuleForTones(rule) {
  if (!rule.startsWith('xform/') && !rule.startsWith('derive/')) return rule;
  const parts = rule.split('/');
  if (parts.length < 4) return rule;
  const op = parts[0];
  const pattern = parts[1];
  const repl = parts[2];
  const rest = parts.slice(3).join('/');
  if (!pattern.endsWith('$')) return rule;

  // Count capturing groups in pattern (excluding non-capturing (?:...) and escaped \()
  let groups = 0;
  for (let i = 0; i < pattern.length; i++) {
    if (pattern[i] === '\\') {
      i++;
      continue;
    }
    if (pattern[i] === '(' && pattern.slice(i, i + 3) !== '(?:' && pattern.slice(i, i + 3) !== '(?<') {
      groups++;
    }
  }
  const newPattern = `${pattern.slice(0, -1)}([1-8]?)$`;
  const newRepl = `${repl}$${groups + 1}`;
  return `${op}/${newPattern}/${newRepl}/${rest}`;
}

/**
 * Format dictionary code with optional compact layer tag e.g. 'ziah8 bung7(C)'.
 */
export function formatDictCode(pengim, layer = '') {
  if (!layer) return pengim;
  const compact = layer.replace(/,/g, '').trim();
  return compact ? `${pengim}(${compact})` : pengim;
}

/**
 * Render a canonical Peng'im string across a single frontend definition.
 */
export function transformReadingForFrontend(pengim, frontend, layer = '') {
  const sylsWithTone = pengim.split(' ');
  const sylsToneless = sylsWithTone.map((s) => s.replace(/[1-8]/g, ''));
  const xformRules = frontend.transform_algebra || [];
  const toneRules = xformRules.map(adaptRuleForTones);

  const tonelessSyls = sylsToneless.map((s) => applyRimeRules(s, xformRules));
  const tonedSyls = sylsWithTone.map((s) => applyRimeRules(s, toneRules));
  const comment = applyRimeRules(formatDictCode(pengim, layer), frontend.comment_format || []);

  return {
    tonelessSyls,
    tonedSyls,
    tonelessKey: tonelessSyls.join(' '),
    toneKey: tonedSyls.join(' '),
    comment,
  };
}

/**
 * Preview a canonical Peng'im string across all 4 frontends.
 */
export function previewAcrossFrontends(pengim, frontends, layer = '') {
  return frontends.map((fe) => ({
    id: fe.id,
    zh_name: fe.zh_name,
    en_name: fe.en_name,
    suffix: fe.suffix,
    ...transformReadingForFrontend(pengim, fe, layer),
  }));
}

/**
 * Apply a frontend's preedit_format to the user's raw ASCII typing buffer.
 */
export function formatPreedit(rawInput, frontend) {
  if (!rawInput) return '';
  return applyRimeRules(rawInput, frontend.preedit_format || []);
}

/**
 * Normalize a single syllable into a canonical fuzzy comparison key for the given
 * accent + frontend, matching the speller algebra derive rules in config/frontends.json
 * and config/accents.json.
 */
function normalizeFuzzySyllable(syl, accent, frontend, stripHAndN = false) {
  let s = syl.toLowerCase();
  const toneMatch = s.match(/([1-8])$/);
  const tone = toneMatch ? toneMatch[1] : '';
  let body = tone ? s.slice(0, -1) : s;

  // Apply frontend keyboard shortcuts & fuzzy spelling equivalences
  body = body.replace(/f/g, 'ng');
  if (frontend.id === 'pengim') {
    body = body.replace(/ao/g, 'au');
    body = body.replace(/^ji/, 'zi').replace(/^qi/, 'ci').replace(/^xi/, 'si');
  } else if (frontend.id === 'gd60') {
    body = body.replace(/v/g, 'ee');
    body = body.replace(/^ji/, 'zi').replace(/^qi/, 'ci').replace(/^xi/, 'si');
  } else if (frontend.id === 'mtr') {
    body = body.replace(/v/g, 'ur');
    body = body.replace(/^c(?!h)/, 'ts');
  } else if (frontend.id === 'ggn') {
    body = body.replace(/v/g, 'eu');
    body = body.replace(/^zi/, 'ji').replace(/^qi/, 'chi').replace(/^xi/, 'si');
  }

  // Apply accent fuzzy coda mergers (e.g. Teochew am->ang, ap->ak, em->eng, ep->ek, im->ing, ip->ik)
  if (accent && accent.coda_mergers && accent.coda_mergers.length > 0) {
    for (const [rawSrc, rawDst] of accent.coda_mergers) {
      let src = rawSrc;
      let dst = rawDst;
      if (frontend.coda_style === 'bg_ee') {
        src = src.replace(/e/g, 'ee').replace(/p$/, 'b');
        dst = dst.replace(/e/g, 'ee').replace(/k$/, 'g');
      }
      if (body.endsWith(src)) {
        body = body.slice(0, -src.length) + dst;
        break;
      }
    }
  }

  if (stripHAndN && body.length > 1) {
    // Allow omitting trailing glottal -h or nasalization -n (not -ng or -en in gd60/ggn)
    if (body.endsWith('h')) {
      body = body.slice(0, -1);
    }
    if (body.endsWith('n') && !body.endsWith('en') && body.length > 1) {
      body = body.slice(0, -1);
    }
  }

  return { body, tone, full: `${body}${tone}` };
}

/**
 * Unpack compact lexicon row: [text, pengim, mask, score, srcIdx, layer?, note?]
 */
export function unpackRow(row, sources, isPhrase) {
  return {
    text: row[0],
    pengim: row[1],
    mask: row[2],
    score: row[3],
    source: sources[row[4]] || '',
    layer: row[5] || '',
    note: row[6] || '',
    isPhrase,
  };
}

export function maskHasAccent(mask, accentIdx) {
  return (mask & (1 << accentIdx)) !== 0;
}

export function maskToAccentIds(mask, accentIds) {
  const list = [];
  for (let i = 0; i < accentIds.length; i++) {
    if (mask & (1 << i)) list.push(accentIds[i]);
  }
  return list;
}

/**
 * Lazily build and cache a per-(accent, frontend) fast index for live IME typing.
 */
const SANDBOX_INDEX_CACHE = new Map();

export function getSandboxIndex(lexicon, accent, frontend) {
  const key = `${accent.id}:${frontend.id}`;
  if (SANDBOX_INDEX_CACHE.has(key)) {
    return SANDBOX_INDEX_CACHE.get(key);
  }

  const accentIdx = lexicon.accents.indexOf(accent.id);
  const entries = [];

  const processRows = (rows, isPhrase) => {
    for (let i = 0; i < rows.length; i++) {
      const row = rows[i];
      if ((row[2] & (1 << accentIdx)) === 0) continue;
      const text = row[0];
      const pengim = row[1];
      const score = row[3];
      const source = lexicon.sources[row[4]] || '';
      const layer = row[5] || '';
      const note = row[6] || '';

      const tr = transformReadingForFrontend(pengim, frontend, layer);
      const fuzzyStrict = tr.tonedSyls.map((s) => normalizeFuzzySyllable(s, accent, frontend, false));
      const fuzzyRelaxed = tr.tonedSyls.map((s) => normalizeFuzzySyllable(s, accent, frontend, true));

      const exactTonelessJoined = tr.tonelessSyls.join('');
      const fuzzyBodyJoined = fuzzyStrict.map((f) => f.body).join('');
      const relaxedBodyJoined = fuzzyRelaxed.map((f) => f.body).join('');
      const abbrev = tr.tonelessSyls.map((s) => s[0] || '').join('');

      entries.push({
        text,
        pengim,
        score,
        source,
        layer,
        note,
        isPhrase,
        tonelessSyls: tr.tonelessSyls,
        tonedSyls: tr.tonedSyls,
        fuzzyStrict,
        fuzzyRelaxed,
        exactTonelessJoined,
        fuzzyBodyJoined,
        relaxedBodyJoined,
        abbrev,
        comment: tr.comment,
      });
    }
  };

  processRows(lexicon.phrases, true);
  processRows(lexicon.chars, false);

  // Pre-sort by everyday Teochew rank descending so scans naturally encounter top candidates first
  entries.sort((a, b) => b.score - a.score);

  SANDBOX_INDEX_CACHE.set(key, entries);
  return entries;
}

/**
 * Match a single token against a single entry syllable, returning tier quality (lower is better) or 0 for no match.
 * 1 = exact match (including tone if query has tone)
 * 2 = exact fuzzy match (coda merger / shortcut / omitted -h/-n)
 * 3 = prefix match
 */
function matchSyllableToken(qTok, qFuzzy, qRelaxed, eToneless, eToned, eStrict, eRelaxed, withTones) {
  const qHasTone = withTones && /[1-8]$/.test(qTok);
  if (qHasTone) {
    if (eToned === qTok) return 1;
    if (eStrict.tone === qFuzzy.tone && eStrict.body === qFuzzy.body) return 2;
    if (eRelaxed.tone === qRelaxed.tone && eRelaxed.body === qRelaxed.body) return 2.2;
    return 0;
  }

  // Toneless query token
  if (eToneless === qTok) return 1;
  if (eStrict.body === qFuzzy.body) return 1.8;
  if (eRelaxed.body === qRelaxed.body) return 2.2;
  if (eToneless.startsWith(qTok)) return 3;
  if (eStrict.body.startsWith(qFuzzy.body)) return 3.3;
  if (eRelaxed.body.startsWith(qRelaxed.body)) return 3.6;
  return 0;
}

/**
 * Query live IME candidates for the user's current composition buffer.
 * Supports:
 * - Single-syllable & multi-syllable queries (space-separated OR continuous spaceless)
 * - Optional tone digits 1-8 when withTones=true
 * - Rime fuzzy rules (coda mergers, f=ng, ao=au, ji/qi/xi, optional trailing -n/-h)
 * - Initial-letter abbreviations (e.g. dz -> 潮州, zb -> 食飯, ggn -> 家己人)
 * - Partial leading-segment fallback so users can compose full sentences seamlessly!
 */
export function querySandboxCandidates(lexicon, accent, frontend, rawInput, withTones, limit = 45) {
  const cleaned = rawInput
    .toLowerCase()
    .replace(withTones ? /[^a-z1-8'\s]/g : /[^a-z'\s]/g, '')
    .trim();

  if (!cleaned) return [];

  const entries = getSandboxIndex(lexicon, accent, frontend);
  const tokens = cleaned.split(/[\s']+/).filter(Boolean);
  const singleToken = tokens.length === 1;
  const joinedQuery = tokens.join('');
  const queryHasDigits = withTones && /[1-8]/.test(joinedQuery);

  const qFuzzyTokens = tokens.map((t) => normalizeFuzzySyllable(t, accent, frontend, false));
  const qRelaxedTokens = tokens.map((t) => normalizeFuzzySyllable(t, accent, frontend, true));

  const results = [];

  for (let i = 0; i < entries.length; i++) {
    const e = entries[i];
    const nSyl = e.tonelessSyls.length;
    let tier = 0;
    let consumedLen = rawInput.length;

    if (tokens.length === nSyl) {
      let worst = 0;
      let ok = true;
      for (let j = 0; j < nSyl; j++) {
        const m = matchSyllableToken(
          tokens[j],
          qFuzzyTokens[j],
          qRelaxedTokens[j],
          e.tonelessSyls[j],
          e.tonedSyls[j],
          e.fuzzyStrict[j],
          e.fuzzyRelaxed[j],
          withTones
        );
        if (!m) {
          ok = false;
          break;
        }
        if (m > worst) worst = m;
      }
      if (ok) {
        tier = worst;
      }
    } else if (singleToken && nSyl > 1) {
      const q = tokens[0];
      const qF = qFuzzyTokens[0].body;
      const qR = qRelaxedTokens[0].body;
      if (!queryHasDigits) {
        // Continuous spaceless phrase match (e.g. 'dieziu' -> 潮州, 'ziahbung' -> 食飯)
        if (e.exactTonelessJoined === q) {
          tier = 1.1;
        } else if (e.fuzzyBodyJoined === qF) {
          tier = 1.9;
        } else if (e.relaxedBodyJoined === qR) {
          tier = 2.3;
        } else if (q.length >= 2 && e.abbrev === q) {
          // Exact initial-letter abbreviation (e.g. dz -> 潮州, ggn -> 家己人)
          tier = 2.6;
        } else if (q.length >= 3 && e.exactTonelessJoined.startsWith(q)) {
          tier = 3.2;
        } else if (q.length >= 3 && e.fuzzyBodyJoined.startsWith(qF)) {
          tier = 3.5;
        }
      } else {
        // Continuous toned phrase (e.g. 'ziah8bung7')
        const joinedToned = e.tonedSyls.join('');
        if (joinedToned === q) {
          tier = 1.1;
        } else if (joinedToned.startsWith(q)) {
          tier = 3.1;
        }
      }
    } else if (tokens.length < nSyl && !queryHasDigits) {
      // Multi-token prefix of a longer phrase (e.g. 'ga gi' -> 家己人)
      let worst = 0;
      let ok = true;
      for (let j = 0; j < tokens.length; j++) {
        const m = matchSyllableToken(
          tokens[j],
          qFuzzyTokens[j],
          qRelaxedTokens[j],
          e.tonelessSyls[j],
          e.tonedSyls[j],
          e.fuzzyStrict[j],
          e.fuzzyRelaxed[j],
          withTones
        );
        if (!m) {
          ok = false;
          break;
        }
        if (m > worst) worst = m;
      }
      if (ok && worst <= 3) {
        tier = 3.8 + (nSyl - tokens.length) * 0.15;
      }
    }

    if (tier > 0) {
      results.push({
        entry: e,
        tier,
        consumedTokens: tokens.length,
        consumedAll: true,
        consumedLen,
      });
    }
  }

  // If the user typed multiple space-separated tokens (e.g. 'ua ziah bung') and full-span
  // phrases are scarce, also surface leading-segment candidates so sentence typing flows smoothly.
  if (tokens.length > 1 && results.length < 8) {
    const firstTok = tokens[0];
    const firstFuzzy = qFuzzyTokens[0];
    const firstRelaxed = qRelaxedTokens[0];
    const restMatch = rawInput.trimStart().slice(firstTok.length).trimStart();

    for (let i = 0; i < entries.length; i++) {
      const e = entries[i];
      if (e.tonelessSyls.length !== 1) continue;
      const m = matchSyllableToken(
        firstTok,
        firstFuzzy,
        firstRelaxed,
        e.tonelessSyls[0],
        e.tonedSyls[0],
        e.fuzzyStrict[0],
        e.fuzzyRelaxed[0],
        withTones
      );
      if (m > 0 && m <= 2.3) {
        results.push({
          entry: e,
          tier: 4.5 + m * 0.2,
          consumedTokens: 1,
          consumedAll: false,
          remainingInput: restMatch,
        });
      }
    }
  }

  // Sort: better tier first, then phrase boost on equal tier, then everyday Teochew rank score
  results.sort((a, b) => {
    const tierDiff = a.tier - b.tier;
    if (Math.abs(tierDiff) > 0.05) return tierDiff;
    if (a.entry.isPhrase !== b.entry.isPhrase && tokens.length > 1) {
      return a.entry.isPhrase ? -1 : 1;
    }
    return b.entry.score - a.entry.score;
  });

  // Deduplicate by (text, pengim)
  const deduped = [];
  const seen = new Set();
  for (const r of results) {
    const k = `${r.entry.text}|${r.entry.pengim}`;
    if (seen.has(k)) continue;
    seen.add(k);
    deduped.push(r);
    if (deduped.length >= limit) break;
  }

  return deduped;
}

/**
 * Search canonical lexicon by Traditional Chinese, Simplified Chinese, canonical Peng'im,
 * OR any of the 4 romanization frontends' spellings.
 */
export function searchLexicon(
  lexicon,
  frontends,
  {
    query = '',
    entryType = 'all',
    accentId = 'all',
    layer = 'all',
    source = 'all',
    limit = 120,
  } = {}
) {
  const rawQ = query.trim();
  const accentIdx = accentId !== 'all' ? lexicon.accents.indexOf(accentId) : -1;
  const hasCjk = /[\u3400-\u9FFF\uF900-\uFAFF\u{20000}-\u{323AF}]/u.test(rawQ);
  const tradQ = hasCjk ? toTraditional(rawQ) : '';
  const latinQ = !hasCjk ? rawQ.toLowerCase().replace(/\s+/g, ' ').trim() : '';
  const latinHasDigits = /[1-8]/.test(latinQ);
  const latinTokens = latinQ ? latinQ.split(' ') : [];

  // Pre-collect matching rows grouped by headword
  const groups = new Map();

  const checkCollection = (rows, isPhrase) => {
    for (let i = 0; i < rows.length; i++) {
      const row = rows[i];
      const text = row[0];
      const pengim = row[1];
      const mask = row[2];
      const score = row[3];
      const src = lexicon.sources[row[4]] || '';
      const rowLayer = row[5] || '';
      const note = row[6] || '';

      if (accentIdx >= 0 && (mask & (1 << accentIdx)) === 0) continue;
      if (source !== 'all' && src !== source) continue;
      if (layer !== 'all') {
        if (!rowLayer || !rowLayer.split(',').includes(layer)) continue;
      }

      let matchRank = 10;

      if (!rawQ) {
        matchRank = isPhrase ? 2 : 3;
      } else if (hasCjk) {
        if (text === rawQ || text === tradQ) {
          matchRank = 0;
        } else if (text.includes(rawQ) || (tradQ && text.includes(tradQ))) {
          matchRank = 1;
        } else if (note && (note.includes(rawQ) || (tradQ && note.includes(tradQ)))) {
          matchRank = 3;
        } else {
          continue;
        }
      } else {
        // Match against canonical Peng'im AND all 4 frontends
        const sylsToned = pengim.split(' ');
        const sylsToneless = sylsToned.map((s) => s.replace(/[1-8]/g, ''));

        let matched = false;
        if (latinHasDigits) {
          if (pengim === latinQ) {
            matchRank = 0;
            matched = true;
          } else if (latinTokens.length === 1 && sylsToned.includes(latinQ)) {
            matchRank = 1;
            matched = true;
          }
        } else {
          const tonelessStr = sylsToneless.join(' ');
          if (tonelessStr === latinQ || sylsToneless.join('') === latinQ) {
            matchRank = 0;
            matched = true;
          } else if (latinTokens.length === 1 && sylsToneless.includes(latinQ)) {
            matchRank = 1;
            matched = true;
          } else if (tonelessStr.startsWith(latinQ)) {
            matchRank = 2;
            matched = true;
          }
        }

        // Also check non-default frontends (gd60, mtr, ggn) if canonical didn't match
        if (!matched) {
          for (let f = 1; f < frontends.length; f++) {
            const tr = transformReadingForFrontend(pengim, frontends[f]);
            if (latinHasDigits) {
              if (tr.toneKey === latinQ || (latinTokens.length === 1 && tr.tonedSyls.includes(latinQ))) {
                matchRank = 1.5;
                matched = true;
                break;
              }
            } else {
              if (
                tr.tonelessKey === latinQ ||
                tr.tonelessSyls.join('') === latinQ ||
                (latinTokens.length === 1 && tr.tonelessSyls.includes(latinQ))
              ) {
                matchRank = 1.5;
                matched = true;
                break;
              }
            }
          }
        }

        if (!matched) continue;
      }

      const item = {
        text,
        pengim,
        mask,
        score,
        source: src,
        layer: rowLayer,
        note,
        isPhrase,
        matchRank,
      };

      const gKey = `${isPhrase ? 'P' : 'C'}:${text}`;
      if (!groups.has(gKey)) {
        groups.set(gKey, {
          key: gKey,
          text,
          isPhrase,
          bestRank: matchRank,
          bestScore: score,
          readings: [item],
        });
      } else {
        const g = groups.get(gKey);
        g.readings.push(item);
        if (matchRank < g.bestRank) g.bestRank = matchRank;
        if (score > g.bestScore) g.bestScore = score;
      }
    }
  };

  if (entryType === 'all' || entryType === 'phrase') {
    checkCollection(lexicon.phrases, true);
  }
  if (entryType === 'all' || entryType === 'char') {
    checkCollection(lexicon.chars, false);
  }

  const list = Array.from(groups.values());
  list.sort((a, b) => {
    if (a.bestRank !== b.bestRank) return a.bestRank - b.bestRank;
    if (b.bestScore !== a.bestScore) return b.bestScore - a.bestScore;
    return a.text.localeCompare(b.text);
  });

  return {
    totalGroups: list.length,
    groups: list.slice(0, limit),
  };
}

/**
 * Retrieve ALL canonical readings (across all 6 accents) for a specific headword,
 * regardless of active search filters, so the Detail Inspector always shows the complete 6-accent picture.
 */
export function getAllReadingsForHeadword(lexicon, text, isPhrase) {
  const rows = isPhrase ? lexicon.phrases : lexicon.chars;
  const out = [];
  for (let i = 0; i < rows.length; i++) {
    const r = rows[i];
    if (r[0] === text) {
      out.push(unpackRow(r, lexicon.sources, isPhrase));
    }
  }
  return out;
}

/**
 * Compare two regional accents across the entire canonical lexicon (ports scripts/lookup.py compare).
 */
export function compareAccents(
  lexicon,
  accentAId,
  accentBId,
  { entryType = 'all', filter = '', limit = 100 } = {}
) {
  const idxA = lexicon.accents.indexOf(accentAId);
  const idxB = lexicon.accents.indexOf(accentBId);
  if (idxA < 0 || idxB < 0 || idxA === idxB) {
    return { totalDiffs: 0, charDiffs: 0, phraseDiffs: 0, diffs: [] };
  }

  const bitA = 1 << idxA;
  const bitB = 1 << idxB;
  const rawFilter = filter.trim();
  const tradFilter = rawFilter ? toTraditional(rawFilter) : '';
  const lowFilter = rawFilter.toLowerCase();

  const collectDiffs = (rows, isPhrase) => {
    const byText = new Map();
    for (let i = 0; i < rows.length; i++) {
      const r = rows[i];
      const mask = r[2];
      const hasA = (mask & bitA) !== 0;
      const hasB = (mask & bitB) !== 0;
      // Fast skip: if BOTH accents share this reading, still need to record in case
      // another reading differs; only care if headword has any asymmetric row!
      if (!hasA && !hasB) continue;
      const text = r[0];
      let rec = byText.get(text);
      if (!rec) {
        rec = { text, isPhrase, score: r[3], a: [], b: [], asymmetric: false };
        byText.set(text, rec);
      }
      if (r[3] > rec.score) rec.score = r[3];
      if (hasA) rec.a.push(r[1]);
      if (hasB) rec.b.push(r[1]);
      if (hasA !== hasB) rec.asymmetric = true;
    }

    const diffs = [];
    for (const rec of byText.values()) {
      if (!rec.asymmetric) continue;
      const aSorted = Array.from(new Set(rec.a)).sort();
      const bSorted = Array.from(new Set(rec.b)).sort();
      if (aSorted.join('|') === bSorted.join('|')) continue;

      if (rawFilter) {
        const hitText = rec.text.includes(rawFilter) || rec.text.includes(tradFilter);
        const hitPengim =
          aSorted.some((p) => p.includes(lowFilter)) ||
          bSorted.some((p) => p.includes(lowFilter));
        if (!hitText && !hitPengim) continue;
      }

      diffs.push({
        text: rec.text,
        isPhrase: rec.isPhrase,
        score: rec.score,
        readingsA: aSorted,
        readingsB: bSorted,
      });
    }
    return diffs;
  };

  const charList = entryType === 'phrase' ? [] : collectDiffs(lexicon.chars, false);
  const phraseList = entryType === 'char' ? [] : collectDiffs(lexicon.phrases, true);

  const combined = [...phraseList, ...charList];
  combined.sort((a, b) => b.score - a.score);

  return {
    totalDiffs: combined.length,
    charDiffs: charList.length,
    phraseDiffs: phraseList.length,
    diffs: combined.slice(0, limit),
  };
}
