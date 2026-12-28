import TSCharacters from 'opencc-js/dict/TSCharacters';
import TSPhrases from 'opencc-js/dict/TSPhrases';
import STCharacters from 'opencc-js/dict/STCharacters';

let tsCharMap = null;
let tsPhraseMap = null;
let tsMaxPhraseLen = 1;
let stCharMap = null;

function parseDict(raw) {
  const map = new Map();
  let maxLen = 1;
  const entries = raw.split('|');
  for (let i = 0; i < entries.length; i++) {
    const entry = entries[i];
    const sp = entry.indexOf(' ');
    if (sp <= 0) continue;
    const key = entry.slice(0, sp);
    // Take first preferred target when multiple space-separated targets exist
    const valPart = entry.slice(sp + 1);
    const nextSp = valPart.indexOf(' ');
    const val = nextSp > 0 ? valPart.slice(0, nextSp) : valPart;
    map.set(key, val);
    const cpLen = Array.from(key).length;
    if (cpLen > maxLen) maxLen = cpLen;
  }
  return { map, maxLen };
}

function ensureTS() {
  if (!tsCharMap) {
    tsCharMap = parseDict(TSCharacters).map;
    const parsedPhrases = parseDict(TSPhrases);
    tsPhraseMap = parsedPhrases.map;
    tsMaxPhraseLen = parsedPhrases.maxLen;
  }
}

function ensureST() {
  if (!stCharMap) {
    stCharMap = parseDict(STCharacters).map;
  }
}

/**
 * Convert Traditional Chinese to Simplified Chinese using OpenCC's TSCharacters + TSPhrases
 * (lightweight ~65 KB bundle vs 1.2 MB full preset).
 */
export function toSimplified(text) {
  if (!text) return '';
  ensureTS();
  const chars = Array.from(text);
  const out = [];
  let i = 0;
  while (i < chars.length) {
    let matched = false;
    const limit = Math.min(tsMaxPhraseLen, chars.length - i);
    for (let len = limit; len >= 2; len--) {
      const slice = chars.slice(i, i + len).join('');
      if (tsPhraseMap.has(slice)) {
        out.push(tsPhraseMap.get(slice));
        i += len;
        matched = true;
        break;
      }
    }
    if (!matched) {
      const ch = chars[i];
      out.push(tsCharMap.get(ch) || ch);
      i += 1;
    }
  }
  return out.join('');
}

/**
 * Convert Simplified Chinese to Traditional Chinese character-by-character so Simplified
 * queries seamlessly find pengim-ime's canonical Traditional headwords.
 */
export function toTraditional(text) {
  if (!text) return '';
  ensureST();
  return Array.from(text)
    .map((ch) => stCharMap.get(ch) || ch)
    .join('');
}

/**
 * Format CJK text according to selected script ('trad' or 'simp').
 */
export function formatScript(text, script) {
  if (!text || script !== 'simp') return text || '';
  return toSimplified(text);
}
