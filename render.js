/* NEGAAR Carpet AI — MapState grid, borders, renderers, exports */
'use strict';

/* ---------------- knot grid ---------------- */
function createMap(W, H) {
  const cells = new Uint8Array(W * H);
  return {
    W, H, cells,
    get(x, y) { return cells[y * W + x]; },
    set(x, y, c) {
      x = Math.floor(x); y = Math.floor(y);   // knot coords are whole knots
      if (x >= 0 && x < W && y >= 0 && y < H) cells[y * W + x] = c & 7;
    }
  };
}

function cloneMap(m) {
  const n = createMap(m.W, m.H);
  n.cells.set(m.cells);
  n.palette = m.palette.slice();
  return n;
}

/* field helpers used by pattern generators via ctx wrapper */
let CUR = null;
function fillField(m, c) {
  for (let y = 0; y < m.H; y++) for (let x = 0; x < m.W; x++) m.set(x, y, c);
}
const ctx = {
  set: (x, y, c) => { if (CUR) CUR.set(x, y, c); }
};
const f = (px) => Math.max(2, Math.round((CUR.kpsi / 60) * px * (CUR.detail || 1)));

/* ---------------- borders ---------------- */
function drawBorders(m, rng) {
  const { W, H } = m;
  const b = borderLayout(W, H, rng);
  const T = b.T, M = b.M, I = b.I;

  // outer guard stripes
  for (let x = 0; x < W; x++) {
    for (let t = 0; t < 2; t++) {
      m.set(x, t, 6); m.set(x, H - 1 - t, 6);
      m.set(t, x < H ? t : t, 6); // noop guard
    }
  }
  for (let y = 0; y < H; y++) {
    m.set(0, y, 6); m.set(W - 1, y, 6);
    m.set(1, y, 7); m.set(W - 2, y, 7);
  }
  for (let x = 0; x < W; x++) {
    m.set(x, 1, 7); m.set(x, H - 2, 7);
  }

  // main outer band T wide
  for (let y = 2; y < H - 2; y++) {
    for (let x = 2; x < W - 2; x++) {
      const edge = Math.min(x - 2, y - 2, (W - 3) - x, (H - 3) - y);
      if (edge < T) m.set(x, y, 0);
    }
  }

  // middle band with running motifs — style varies by design
  const bandStyle = pick(rng, ['diamonds', 'zigzag', 'dotted', 'plain']);
  for (let y = 2; y < H - 2; y++) {
    for (let x = 2; x < W - 2; x++) {
      const edge = Math.min(x - 2, y - 2, (W - 3) - x, (H - 3) - y);
      if (edge >= T && edge < T + M) {
        m.set(x, y, 5);
        const bandMid = T + Math.floor(M / 2);
        if (bandStyle === 'diamonds') {
          if ((y === bandMid && (x - T) % 6 === 0)) m.set(x, y, 2);
          if ((x === bandMid + 2 && (y - T) % 6 === 0)) m.set(x, y, 2);
        } else if (bandStyle === 'zigzag') {
          const z = Math.abs(((x - T) % 8) - 4);
          if (y === bandMid - 2 + z) m.set(x, y, 2);
        } else if (bandStyle === 'dotted') {
          if (((x - T) + (y - T)) % 4 === 0 && y === bandMid) m.set(x, y, 2);
        }         // plain: solid band, no overlay
      }
    }
  }

  // inner stripe
  for (let y = 2; y < H - 2; y++) {
    for (let x = 2; x < W - 2; x++) {
      const edge = Math.min(x - 2, y - 2, (W - 3) - x, (H - 3) - y);
      if (edge === T + M) m.set(x, y, 4);
    }
  }
}

/* ---------------- design synthesis ---------------- */
function generateDesign(opts) {
  const rng = makeRng(opts.seed);
  const plan = weavePlan(opts.sizeCm, opts.complexity, rng);
  const m = createMap(plan.W, plan.H);
  CUR = m;
  m.kpsi = plan.kpsi;
  m.detail = 0.6 + 0.8 * opts.complexity;

  const { palette, parsed } = buildPalette(opts.paletteKind, opts.desc, rng);
  m.palette = palette;

  // style: parsed from description, else from picker, else random traditional
  let style = parsed.style || opts.style || null;
  if (!style) {
    const trad = ['gul', 'filpai', 'lachak', 'herati', 'boteh'];
    const mod = ['modern', 'kilim', 'bam', 'floral'];
    style = rng() < 0.6 ? trad[Math.floor(rng() * trad.length)]
                        : mod[Math.floor(rng() * mod.length)];
  }
  m.style = style;

  // palette ordering: put description colors first for bigger visual presence
  const pal = palette.slice();
  if (parsed.colors.length && (style === 'modern' || style === 'bam' || style === 'kilim')) {
    // modern styles like the named color prominent
    m.palette = pal;
  }

  const gen = GENERATORS[style] || genGul;
  gen(m, rng);
  drawBorders(m, rng);

  const state = {
    id: 'd' + opts.seed.toString(36),
    seed: opts.seed,
    style, W: m.W, H: m.H, kpsi: plan.kpsi,
    sizeCm: opts.sizeCm.slice(),
    palette: m.palette.slice(),
    paletteKind: opts.paletteKind,
    complexity: opts.complexity,
    desc: opts.desc || '',
    // store the full knot grid so the weaving map is a true conversion
    grid: Array.from(m.cells),
  };
  CUR = null;
  return state;
}

/* ---------------- refine: mutate a design ---------------- */
function refineDesign(state, note, seedShift) {
  const seed = (state.seed + 7919 * (seedShift || 1)) >>> 0;
  const opts = {
    seed,
    sizeCm: state.sizeCm,
    complexity: clamp(state.complexity + (Math.random() - 0.5) * 0.25, 0.15, 0.95),
    paletteKind: 'traditional',
    desc: (state.desc + ' ' + (note || '')).trim(),
    style: state.style,
  };
  const next = generateDesign(opts);
  // keep the user's recolored yarns
  next.palette = state.palette.map((c, i) => c || next.palette[i]);
  return next;
}

/* ---------------- rendering: card previews ---------------- */
function renderCard(canvas, state) {
  const W = state.W, H = state.H;
  const dpr = 1;
  const w = 360;
  const h = Math.max(1, Math.round(w * H / W));
  canvas.width = w; canvas.height = h;
  const g = canvas.getContext('2d');
  g.fillStyle = '#efe7d6'; g.fillRect(0, 0, w, h);
  const cs = w / W;
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      g.fillStyle = state.palette[state.grid[y * W + x]];
      g.fillRect(Math.round(x * cs), Math.round(y * cs), Math.ceil(cs) + 1, Math.ceil(cs) + 1);
    }
  }
}

/* ---------------- rendering: weaving map ---------------- */
function renderWeavingMap(canvas, state, cell) {
  const W = state.W, H = state.H;
  const marginL = 26, marginT = 26, marginR = 8, marginB = 8;
  canvas.width = marginL + W * cell + marginR;
  canvas.height = marginT + H * cell + marginB;
  const g = canvas.getContext('2d');
  g.fillStyle = '#ffffff';
  g.fillRect(0, 0, canvas.width, canvas.height);

  // cells
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      g.fillStyle = state.palette[state.grid[y * W + x]];
      g.fillRect(marginL + x * cell, marginT + y * cell, cell, cell);
    }
  }
  // grid lines
  g.strokeStyle = 'rgba(0,0,0,0.18)';
  g.lineWidth = 1;
  g.beginPath();
  for (let x = 0; x <= W; x++) {
    g.moveTo(marginL + x * cell + 0.5, marginT);
    g.lineTo(marginL + x * cell + 0.5, marginT + H * cell);
  }
  for (let y = 0; y <= H; y++) {
    g.moveTo(marginL, marginT + y * cell + 0.5);
    g.lineTo(marginL + W * cell, marginT + y * cell + 0.5);
  }
  g.stroke();
  // bold guides every 10
  g.strokeStyle = 'rgba(0,0,0,0.4)';
  g.beginPath();
  for (let x = 10; x < W; x += 10) {
    g.moveTo(marginL + x * cell + 0.5, marginT);
    g.lineTo(marginL + x * cell + 0.5, marginT + H * cell);
  }
  for (let y = 10; y < H; y += 10) {
    g.moveTo(marginL, marginT + y * cell + 0.5);
    g.lineTo(marginL + W * cell, marginT + y * cell + 0.5);
  }
  g.stroke();

  // numbers (suppressed at very small cell sizes — they would overlap)
  if (cell >= 3) {
    g.fillStyle = '#1b1b1e';
    g.font = '10px Manrope, sans-serif';
    g.textAlign = 'center';
    for (let x = 10; x < W; x += 10) g.fillText(String(x), marginL + x * cell, marginT - 5);
    g.textAlign = 'right';
    for (let y = 10; y < H; y += 10) g.fillText(String(y), marginL - 4, marginT + y * cell + 10);
  }
}

/* ---------------- exports ---------------- */
function exportCsv(state, lang) {
  const T = (lang === 'fa') ? { row: 'ردیف', note: 'NEGAAR Carpet AI — نقشهٔ بافت' }
                            : { row: 'row', note: 'NEGAAR Carpet AI — weaving map' };
  let out = '\uFEFF' + T.note + '\n';
  out += `${T.row},` + Array.from({ length: state.W }, (_, i) => i + 1).join(',') + '\n';
  for (let y = 0; y < state.H; y++) {
    out += (y + 1) + ',' + Array.from({ length: state.W }, (_, x) => state.grid[y * state.W + x] + 1).join(',') + '\n';
  }
  out += '\n';
  out += (lang === 'fa' ? 'رنگ,کد' : 'color,code') + '\n';
  state.palette.forEach((hex, i) => {
    out += `${i + 1},${hex}\n`;
  });
  return out;
}

function downloadBlob(name, blob, onDone, onError) {
  const fail = (e) => { if (onError) { try { onError(e); } catch (_) {} } };
  try {
    if (!blob) { fail(new Error('empty file data')); return; }
    /* Android share backend matches BARE mime types only — a type with
       parameters (e.g. "text/csv;charset=utf-8") is rejected at share time.
       The file content itself keeps its UTF-8 BOM, so encoding is safe. */
    const mime = (blob.type || 'application/octet-stream').split(';')[0].trim()
                 || 'application/octet-stream';
    const isImage = /^image\//.test(mime);
    /* Touch devices (Android): the native share sheet is the reliable path —
       in-app browsers (Telegram/WhatsApp) often block blob: anchor downloads. */
    const doAnchor = () => {
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = name;
      a.rel = 'noopener';
      document.body.appendChild(a);
      a.click();
      /* keep the blob URL alive long enough for slow mobile download starts */
      setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 10000);
      if (onDone) onDone();
    };
    let shareable = false, file = null;
    try {
      file = new File([blob], name, { type: mime });
      shareable = !!(navigator.share && navigator.canShare &&
        navigator.canShare({ files: [file] }) &&
        matchMedia('(pointer: coarse)').matches);
    } catch (_) { shareable = false; }
    if (shareable && file) {
      navigator.share({ files: [file], title: name }).then(
        () => { if (onDone) onDone(); },
        (e) => {
          if (e && e.name === 'AbortError') return;   // user closed the sheet
          /* CSV/text shares can be refused on some Android targets —
             retry with the classic anchor download before giving up.
             (Image shares are left exactly as they were.) */
          if (!isImage) { try { doAnchor(); return; } catch (e2) { fail(e2); return; } }
          fail(e);
        });
      return;
    }
    doAnchor();
  } catch (e) { fail(e); }
}
