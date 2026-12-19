/* NEGAAR Carpet AI — engine core: RNG, palettes, description parser */
'use strict';

function makeRng(seed) {
  let s = seed >>> 0;
  return function () {
    s = (s + 0x6D2B79F5) | 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function clamp(v, lo, hi) {
  return Math.max(lo, Math.min(hi, v));
}

/* -------- color helpers -------- */
function hexToRgb(hex) {
  const h = hex.replace('#', '');
  return [
    parseInt(h.slice(0, 2), 16),
    parseInt(h.slice(2, 4), 16),
    parseInt(h.slice(4, 6), 16)
  ];
}

function rgbToHex(r, g, b) {
  const c = (n) => clamp(Math.round(n), 0, 255).toString(16).padStart(2, '0');
  return '#' + c(r) + c(g) + c(b);
}

function shade(hex, f) {
  const [r, g, b] = hexToRgb(hex);
  if (f >= 0) {
    return rgbToHex(r + (255 - r) * f, g + (255 - g) * f, b + (255 - b) * f);
  }
  const k = 1 + f;
  return rgbToHex(r * k, g * k, b * k);
}

function luminance(hex) {
  const [r, g, b] = hexToRgb(hex);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function hueOf(hex) {
  const [r, g, b] = hexToRgb(hex).map((v) => v / 255);
  const max = Math.max(r, g, b), min = Math.min(r, g, b);
  if (max === min) return 0;
  const d = max - min;
  let h;
  if (max === r) h = ((g - b) / d) % 6;
  else if (max === g) h = (b - r) / d + 2;
  else h = (r - g) / d + 4;
  return ((h * 60) + 360) % 360;
}

function randomHex(rng) {
  const n = Math.floor(rng() * 0xffffff);
  return '#' + n.toString(16).padStart(6, '0').toUpperCase();
}

/* -------- palette catalog -------- */
const PALETTES = {
  traditional: ['#7f1d2b', '#2b3a67', '#e8dcc3', '#b48a3c', '#1d3a2b', '#8a5a12', '#1b1b1e', '#4b2e83'],
  gulred:      ['#a8322d', '#5a1216', '#e8dcc3', '#c9a227', '#2b3a67', '#b46a3c', '#1b1b1e', '#8a5a12'],
  sistani:     ['#b46a3c', '#8a5a12', '#e8dcc3', '#6b4a1f', '#7f1d2b', '#4d5a3a', '#2b2417', '#c9a227'],
  baluchi:     ['#1b1b1e', '#5a1216', '#e8dcc3', '#4b2e83', '#2b3a67', '#b48a3c', '#6b4a1f', '#a8322d'],
  modern:      ['#c0392b', '#e67e22', '#f1c40f', '#1a7f4f', '#2c3e70', '#8e5a3b', '#f6f1e7', '#2b2417'],
  moderncool:  ['#2b6777', '#52ab98', '#c8d8e4', '#88a9c3', '#1b1b1e', '#f2f0eb', '#c0392b', '#3c5a6e'],
  pastel:      ['#e9c46a', '#f4a261', '#e76f51', '#2a9d8f', '#264653', '#f6f1e7', '#8ecae6', '#c9a227'],
};

/* -------- family palettes used by the description parser -------- */
const SHADES = {
  red:    ['#a8322d', '#7f1d2b', '#b3413a', '#8f1d2f', '#5a1216'],
  blue:   ['#2b3a67', '#1d3a6b', '#3d5a80', '#1b2a4a', '#2b6777'],
  cream:  ['#e8dcc3', '#f1e6cf', '#e0d0b0', '#f6f1e7', '#d9c9a3'],
  gold:   ['#c9a227', '#b48a3c', '#e0b84a', '#8a5a12', '#d4af37'],
  green:  ['#1d3a2b', '#2a9d8f', '#3f5a34', '#4d5a3a', '#52ab98'],
  brown:  ['#6b4a1f', '#8a5a12', '#4d3320', '#b46a3c', '#8e5a3b'],
  black:  ['#1b1b1e', '#2b2417', '#101012', '#3a3a3e', '#1a1a2e'],
  purple: ['#4b2e83', '#6a4c93', '#2b1b4a', '#7b4b94', '#5a2a6e'],
};
const FAMILIES = Object.keys(SHADES);

/* -------- description parser (English + Dari) -------- */
const COLOR_HINTS = {
  red:    ['red', 'crimson', 'burgundy', 'maroon', 'rose', 'سرخ', 'قرمز', 'سورخ'],
  blue:   ['blue', 'navy', 'teal', 'سرمه', 'آبی', 'نیلی', 'سیر'],
  cream:  ['cream', 'beige', 'ivory', 'white', 'کرم', 'سفید', 'بژ', 'سپید'],
  gold:   ['gold', 'yellow', 'golden', 'طلای', 'طلا', 'زرد', 'زعفران'],
  green:  ['green', 'olive', 'emerald', 'سبز', 'زیتون'],
  brown:  ['brown', 'tan', 'rust', 'coffee', 'قهوه', 'بادام', 'خاکی', 'حنایی'],
  black:  ['black', 'charcoal', 'سیاه', 'تیره', 'شب', 'مشکی'],
  purple: ['purple', 'violet', 'بنفش', 'ارغوانی', 'بادنجانی'],
};

const STYLE_HINTS = [
  ['lachak', ['lachak', 'medallion', 'ترنج', 'لچک']],
  ['herati', ['herati', 'ماهی', 'هراتی']],
  ['filpai', ['filpai', 'فیلپای', 'فیل پی']],
  ['boteh',  ['boteh', 'paisley', 'بوته', 'پایزلی']],
  ['gul',    [' gul', 'گل ', 'guls', 'afghan gul']],
  ['kilim',  ['kilim', 'گلیم', 'stripe', 'نوار']],
  ['modern', ['modern', 'abstract', 'مدرن', 'آبستراک']],
  ['bam',    ['bam', 'mist', 'fog', 'gradient', 'موج', 'مه']],
  ['floral', ['floral', 'flower', 'گل‌ها']],
];

function parseDescription(desc) {
  const s = ' ' + (desc || '').toLowerCase().trim() + ' ';
  const colors = [];
  for (const key of Object.keys(COLOR_HINTS)) {
    if (COLOR_HINTS[key].some((h) => s.includes(h))) {
      colors.push(key);
      if (colors.length >= 3) break;
    }
  }
  let style = null;
  for (const [name, hints] of STYLE_HINTS) {
    if (hints.some((h) => s.includes(h))) { style = name; break; }
  }
  return { colors, style };
}

/* -------- build an 8-color palette from base + description -------- */
function buildPalette(kind, desc, rng) {
  const base = PALETTES[kind] ? PALETTES[kind].slice() : PALETTES.traditional.slice();
  const parsed = parseDescription(desc);
  const palette = base.slice();

  // fill any missing families first so all 8 slots are real carpet colors
  for (let i = 0; i < 8; i++) {
    const fam = FAMILIES[i % FAMILIES.length];
    const arr = SHADES[fam];
    if (!arr.includes(palette[i]) && rng() < 0.35) {
      palette[i] = arr[Math.floor(rng() * arr.length)];
    }
  }

  // colors named in the description get pushed to the front slots
  parsed.colors.forEach((fam, idx) => {
    const arr = SHADES[fam];
    palette[idx] = arr[Math.floor(rng() * arr.length)];
  });

  // gentle harmonization: keep everything earthy-coherent
  if (rng() < 0.5) {
    for (let i = 3; i < 8; i++) {
      const fam = FAMILIES[Math.floor(rng() * FAMILIES.length)];
      const arr = SHADES[fam];
      if (rng() < 0.4) palette[i] = arr[Math.floor(rng() * arr.length)];
    }
  }
  return { palette, parsed };
}

/* -------- weave plan: cm -> knot grid -------- */
function weavePlan(sizeCm, complexity, rng) {
  const kpsi = 25 + 95 * complexity;                 // knots per inch²
  const W = clamp(Math.round((sizeCm[0] / 2.54) * Math.sqrt(kpsi)), 16, 176);
  const H = clamp(Math.round((sizeCm[1] / 2.54) * Math.sqrt(kpsi)), 16, 176);
  return { W, H, kpsi: Math.round(kpsi) };
}

/* -------- border thickness layout -------- */
function borderLayout(W, H, rng) {
  const T = 5 + 2 * Math.floor(rng() * 3);
  const M = 3 + 2 * Math.floor(rng() * 2);
  const I = 2 + 2 * Math.floor(rng() * 2);
  const half = Math.floor(Math.min(W, H) * 0.14);
  return {
    T: Math.max(2, Math.min(T, half)),
    M: Math.max(1, Math.min(M, half - 2)),
    I: Math.max(1, Math.min(I, half - 3))
  };
}

/* -------- D2: semantic color groups --------
   Classifies each yarn code by its GEOMETRY in the finished design:
   yarns confined to the outer frame = borders; field yarns ranked by
   area = background, central motifs, secondary motifs, rare accents.
   Pure labeling — never modifies the grid or the palette. */
function classifyRoles(grid, W, H) {
  const counts = new Array(8).fill(0);
  const borderCounts = new Array(8).fill(0);
  const depth = clamp(Math.round(Math.min(W, H) * 0.14), 3, 24);
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const c = grid[y * W + x];
      if (c < 0 || c > 7) continue;
      counts[c]++;
      const edge = Math.min(x, y, W - 1 - x, H - 1 - y);
      if (edge < depth) borderCounts[c]++;
    }
  }
  const borderRatio = (c) => (counts[c] ? borderCounts[c] / counts[c] : 0);
  const border = [];
  for (let c = 0; c < 8; c++) {
    if (counts[c] && borderRatio(c) >= 0.5) border.push(c);
  }
  if (!border.length) {
    /* fallback: the yarn most concentrated in the frame */
    let best = -1, bestR = 0;
    for (let c = 0; c < 8; c++) {
      if (counts[c] && borderCounts[c] && borderRatio(c) > bestR) {
        bestR = borderRatio(c); best = c;
      }
    }
    if (best >= 0) border.push(best);
  }
  const inGroup = (arr, c) => arr.indexOf(c) !== -1;
  const field = [];
  for (let c = 0; c < 8; c++) {
    if (counts[c] && !inGroup(border, c)) field.push(c);
  }
  field.sort((a, b) => counts[b] - counts[a]);
  const background = field.length ? [field.shift()] : [];
  const central = field.splice(0, Math.min(2, field.length));
  const secondary = field.splice(0, Math.min(2, field.length));
  const accent = field.slice();
  /* unused yarns: still editable via the accent row, never in the legend */
  for (let c = 0; c < 8; c++) {
    if (!counts[c] && !inGroup(border, c) && !inGroup(background, c) &&
        !inGroup(central, c) && !inGroup(secondary, c) && !inGroup(accent, c)) {
      accent.push(c);
    }
  }
  return { background, central, secondary, border, accent, counts };
}

