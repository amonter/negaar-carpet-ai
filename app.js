/* NEGAAR Carpet AI — controller: UI, state, i18n, map view, downloads */
'use strict';

(function () {
  /* ================= state ================= */
  const S = {
    lang: localStorage.getItem('negaar-lang') || 'en',
    designs: [],
    count: 5,
    paletteKind: 'traditional',
    style: '',
    sizeCm: [80, 120],
    complexity: 0.55,
    colors: PALETTES.traditional.slice(),
    map: null,          // current design state shown in map view
    mapW: null, mapH: null,
    mapColors: null,    // recolored yarn palette (null = original)
    origin: [],
    roles: null,        // D2: semantic color groups for the current design
    colorways: [],      // D3: saved colorways of the CURRENT design (session-only)
    cwSeq: 0,           // D3: auto-name counter per design
    activeCw: 'origin', // D3: 'origin' | colorway id | null (unsaved edits)
    fromRefine: false,
  };

  const $ = (id) => document.getElementById(id);
  const T = () => I18N[S.lang];

  /* ================= i18n ================= */
  function applyLang() {
    const fa = S.lang === 'fa';
    document.documentElement.lang = fa ? 'fa' : 'en';
    document.documentElement.dir = fa ? 'rtl' : 'ltr';
    $('langEn').classList.toggle('active', !fa);
    $('langFa').classList.toggle('active', fa);
    document.querySelectorAll('[data-i18n]').forEach((el) => {
      const k = el.getAttribute('data-i18n');
      if (I18N[S.lang][k] && el.children.length === 0) el.textContent = I18N[S.lang][k];
    });
    document.querySelectorAll('[data-i18n-ph]').forEach((el) => {
      const k = el.getAttribute('data-i18n-ph');
      if (I18N[S.lang][k]) el.placeholder = I18N[S.lang][k];
    });
    buildSelects();
    if (S.map) openMap(S.map, { keepView: true });
  }

  $('langEn').addEventListener('click', () => { S.lang = 'en'; localStorage.setItem('negaar-lang', 'en'); applyLang(); });
  $('langFa').addEventListener('click', () => { S.lang = 'fa'; localStorage.setItem('negaar-lang', 'fa'); applyLang(); });

  /* ================= selects ================= */
  const STYLES = [
    ['', 'auto'], ['gul', 'gul'], ['filpai', 'filpai'], ['boteh', 'boteh'],
    ['lachak', 'lachak'], ['herati', 'herati'], ['geometric', 'geometric'],
    ['modern', 'modern'], ['kilim', 'kilim'], ['bam', 'bam'], ['floral', 'floral'],
  ];
  const PAL_LABELS = {
    traditional: 'paletteTraditional', gulred: 'paletteGulRed', sistani: 'paletteSistani',
    baluchi: 'paletteBaluchi', modern: 'paletteModern', moderncool: 'paletteModern2',
    pastel: 'palettePastel', custom: 'paletteCustom',
  };
  const SIZES = [[40, 60], [80, 120], [80, 300], [120, 180], [200, 300], [250, 350], [300, 400], ['custom']];

  function buildSelects() {
    const t = T();
    const st = $('inStyle');
    st.innerHTML = STYLES.map(([v, k]) =>
      `<option value="${v}">${v ? t['d_' + v].split('—')[0].split(':')[0] : (S.lang === 'fa' ? 'هوش مصنوعی انتخاب می‌کند' : 'AI picks the best fit')}</option>`).join('');
    st.value = S.style;

    const pa = $('inPalette');
    pa.innerHTML = Object.keys(PAL_LABELS).map((k) =>
      `<option value="${k}">${t[PAL_LABELS[k]]}</option>`).join('');
    pa.value = S.paletteKind;

    const sz = $('inSize');
    sz.innerHTML = SIZES.map(([w, h]) =>
      h ? `<option value="${w}x${h}">${w} × ${h} ${t.cm}</option>`
        : `<option value="custom">${S.lang === 'fa' ? 'اندازهٔ دلخواه' : 'Custom size'}</option>`).join('');
    const cur = S.sizeCm.join('x');
    sz.value = SIZES.some(([w, h]) => h && `${w}x${h}` === cur) ? cur : 'custom';
    $('customSize').classList.toggle('hidden', sz.value !== 'custom');

    // count segment
    document.querySelectorAll('#inCount button').forEach((b) => {
      b.classList.toggle('active', +b.dataset.n === S.count);
    });
    $('complexityVal').textContent = Math.round(S.complexity * 100) + '%';
    renderSwatches();
  }

  /* ================= palette swatches ================= */
  function renderSwatches() {
    const box = $('paletteSwatches');
    box.innerHTML = '';
    S.colors.forEach((c, i) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'swatch';
      b.style.background = c;
      b.dataset.name = c.toUpperCase();
      b.title = c.toUpperCase();
      b.addEventListener('click', () => colorPicker(c, (hex) => { S.colors[i] = hex; renderSwatches(); toast(hex.toUpperCase()); }));
      box.appendChild(b);
    });
  }

  function colorPicker(current, cb) {
    const inp = document.createElement('input');
    inp.type = 'color';
    inp.value = current;
    inp.style.cssText = 'position:fixed;left:-100px;top:-100px;width:1px;height:1px;';
    document.body.appendChild(inp);
    inp.addEventListener('change', () => { cb(inp.value); inp.remove(); });
    inp.addEventListener('blur', () => setTimeout(() => inp.remove(), 300));
    inp.click();
  }

  /* ================= form wiring ================= */
  $('inDesc').addEventListener('input', (e) => {
    const parsed = parseDescription(e.target.value);
    if (parsed.style && parsed.style !== S.style) {
      S.style = parsed.style;
      $('inStyle').value = parsed.style;
    }
    if (parsed.colors.length) {
      const cols = S.colors.slice();
      parsed.colors.forEach((fam, i) => {
        const arr = SHADES[fam];
        cols[i] = arr[Math.floor(Math.random() * arr.length)];
      });
      S.colors = cols;
      renderSwatches();
    }
  });
  $('inStyle').addEventListener('change', (e) => { S.style = e.target.value; });
  $('inPalette').addEventListener('change', (e) => {
    S.paletteKind = e.target.value;
    S.colors = (PALETTES[S.paletteKind] || PALETTES.traditional).slice();
    renderSwatches();
  });
  $('inSize').addEventListener('change', (e) => {
    if (e.target.value === 'custom') {
      $('customSize').classList.remove('hidden');
      const w = +$('inCw').value || 80, h = +$('inCh').value || 120;
      S.sizeCm = [clamp(w, 20, 600), clamp(h, 20, 600)];
    } else {
      $('customSize').classList.add('hidden');
      S.sizeCm = e.target.value.split('x').map(Number);
    }
  });
  $('inCw').addEventListener('input', () => { S.sizeCm = [clamp(+$('inCw').value || 80, 20, 600), S.sizeCm[1]]; });
  $('inCh').addEventListener('input', () => { S.sizeCm = [S.sizeCm[0], clamp(+$('inCh').value || 120, 20, 600)]; });
  $('inComplexity').addEventListener('input', (e) => {
    S.complexity = e.target.value / 100;
    $('complexityVal').textContent = e.target.value + '%';
  });
  document.querySelectorAll('#inCount button').forEach((b) => {
    b.addEventListener('click', () => { S.count = +b.dataset.n; buildSelects(); });
  });

  /* ================= tabs ================= */
  function showTab(which) {
    const design = which === 'design';
    $('view-design').hidden = !design;
    $('view-map').hidden = design;
    $('tab-design').classList.toggle('active', design);
    $('tab-map').classList.toggle('active', !design);
    window.scrollTo({ top: 0 });
  }
  $('tab-design').addEventListener('click', () => showTab('design'));
  $('tab-map').addEventListener('click', () => {
    if (S.map) openMap(S.map, { keepView: true }); else showTab('map');
  });
  $('btnGoDesign').addEventListener('click', () => showTab('design'));
  $('btnBack').addEventListener('click', () => showTab('design'));

  /* ================= generate ================= */
  let busy = false;
  $('btnGenerate').addEventListener('click', () => {
    if (busy) return;
    busy = true;
    $('btnGenerate').disabled = true;
    $('resultsEmpty').hidden = true;
    const box = $('results');
    box.hidden = false;
    box.innerHTML = `<div class="gen-note" style="grid-column:1/-1"><div class="spinner"></div>${T().generating}</div>`;

    setTimeout(() => {
      const desc = $('inDesc').value.trim();
      const parsed = parseDescription(desc);
      S.designs = [];
      for (let i = 0; i < S.count; i++) {
        const seed = (Date.now() + i * 104729 + Math.floor(Math.random() * 1e9)) >>> 0;
        const opts = {
          seed,
          sizeCm: S.sizeCm,
          complexity: S.complexity,
          paletteKind: S.paletteKind,
          desc,
          style: parsed.style || S.style || null,
        };
        const d = generateDesign(opts);
        // user-edited colors override the generated palette
        d.palette = S.colors.map((c, j) => (S.paletteKind === 'custom' ? c : (j < 3 && parsed.colors.length ? d.palette[j] : c)));
        S.designs.push(d);
      }
      renderCards();
      busy = false;
      $('btnGenerate').disabled = false;
    }, 380);
  });

  /* ================= result cards ================= */
  function nameFor(i) {
    const t = T();
    const names = [t.nameA, t.nameB, t.nameC, t.nameD, t.nameE, t.nameF];
    return `${t.designOf} ${names[i % names.length]}`;
  }

  function renderCards() {
    const box = $('results');
    box.innerHTML = '';
    S.designs.forEach((d, i) => {
      const card = document.createElement('div');
      card.className = 'card';
      const trad = ['gul', 'filpai', 'boteh', 'lachak', 'herati', 'geometric'].includes(d.style);
      card.innerHTML = `
        <canvas></canvas>
        <div class="card-body">
          <div class="card-name">${nameFor(i)}
            <span class="badge ${trad ? '' : 'mod'}">${d.style}</span>
            ${d.fromRefine ? '<span class="badge fav">✦ ' + T().refineGo + '</span>' : ''}
          </div>
          <p class="card-desc">${T()['d_' + d.style] || ''}</p>
          <p class="card-desc">${d.sizeCm[0]}×${d.sizeCm[1]} cm • ${d.W}×${d.H} ${T().phKnots}</p>
          <div class="card-actions">
            <button type="button" class="primary mkmap">${T().makeMap}</button>
            <button type="button" class="btn2 redraw" title="${T().redraw}">↻</button>
          </div>
          <div class="refine-box">
            <input type="text" placeholder="${T().refinePh}">
            <button type="button" class="btn2 refinego">${T().refineGo}</button>
          </div>
        </div>`;
      const cv = card.querySelector('canvas');
      renderCard(cv, d);
      cv.addEventListener('click', () => openMap(d));
      card.querySelector('.mkmap').addEventListener('click', () => openMap(d));
      card.querySelector('.redraw').addEventListener('click', () => {
        const seed = (d.seed + 104729 + Math.floor(Math.random() * 1e9)) >>> 0;
        const nd = generateDesign({ ...d, seed });
        nd.palette = d.palette.slice();
        nd.fromRefine = d.fromRefine;
        S.designs[i] = nd;
        renderCards();
      });
      const inp = card.querySelector('.refine-box input');
      card.querySelector('.refinego').addEventListener('click', () => {
        const note = inp.value.trim();
        const nd = refineDesign(d, note, 1 + Math.floor(Math.random() * 3));
        nd.fromRefine = true;
        S.designs[i] = nd;
        renderCards();
      });
      inp.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') card.querySelector('.refinego').click();
      });
      box.appendChild(card);
    });
  }

  /* ---- D4: lightweight local persistence (localStorage only, optional) ----
     Stores the last-opened design + its saved colorways so they survive a
     page refresh. Silently does nothing when storage is unavailable. */
  const cwKey = (id) => 'negaar-cw-' + id;

  function saveLastDesign() {
    try {
      const d = S.map;
      if (!d) return;
      localStorage.setItem('negaar-last-design', JSON.stringify({
        id: d.id, seed: d.seed, style: d.style, W: d.W, H: d.H, kpsi: d.kpsi,
        sizeCm: d.sizeCm, palette: d.palette, paletteKind: d.paletteKind,
        complexity: d.complexity, desc: d.desc, fromRefine: !!d.fromRefine,
        grid: Array.from(d.grid).join(''),   /* values 0-7 -> one digit each */
      }));
    } catch (_) { /* quota/private mode: persistence stays off */ }
  }

  function loadLastDesign() {
    try {
      const o = JSON.parse(localStorage.getItem('negaar-last-design') || 'null');
      if (!o || !o.grid || !o.W || !o.H || !Array.isArray(o.palette)) return null;
      const g = new Uint8Array(o.W * o.H);
      for (let i = 0; i < g.length; i++) g[i] = +o.grid[i] || 0;
      o.grid = g;
      return o;
    } catch (_) { return null; }
  }

  function persistCw() {
    try {
      if (!S.map) return;
      localStorage.setItem(cwKey(S.map.id),
        JSON.stringify({ colorways: S.colorways, cwSeq: S.cwSeq }));
    } catch (_) { /* optional */ }
  }

  function restoreCw(id) {
    try {
      const o = JSON.parse(localStorage.getItem(cwKey(id)) || 'null');
      if (o && Array.isArray(o.colorways)) {
        S.colorways = o.colorways;
        S.cwSeq = o.cwSeq || o.colorways.length;
      }
    } catch (_) { /* optional */ }
  }

  function offerRestore() {
    const last = loadLastDesign();
    if (!last) return;
    const box = $('mapEmpty');
    const rb = document.createElement('button');
    rb.type = 'button';
    rb.id = 'btnRestore';
    rb.className = 'primary';
    rb.textContent = T().restoreDesign;
    rb.addEventListener('click', () => openMap(last));
    box.appendChild(rb);
  }

  /* ================= weaving map ================= */
  function openMap(d, opts = {}) {
    const prev = S.map;
    S.map = d;
    // reset yarn colors when a different design is opened
    if (!S.mapColors || !prev || prev.id !== d.id || S.origin.length !== d.palette.length) {
      S.mapColors = d.palette.slice();
    }
    // saved colorways belong to ONE design — clear them when it changes,
    // then re-attach any colorways persisted earlier for THIS design
    if (!prev || prev.id !== d.id) {
      S.colorways = [];
      S.cwSeq = 0;
      S.activeCw = 'origin';
      restoreCw(d.id);
    }
    S.origin = d.palette.slice();
    S.roles = classifyRoles(d.grid, d.W, d.H);
    if (!opts.keepView || !S.mapW) {
      // default map resolution = the design's true knot grid (exact match)
      S.mapW = clamp(d.W, 8, 180);
      S.mapH = clamp(d.H, 8, 180);
    }
    showTab('map');
    $('mapEmpty').hidden = true;
    $('mapWrap').hidden = false;
    const t = T();
    $('mapTitle').textContent = `${t.mapReady} — ${d.sizeCm[0]}×${d.sizeCm[1]} cm`;
    $('mapSub').textContent = `${t.gridLbl}: ${S.mapW}×${S.mapH} ${t.phKnots} • ${t.patternLab}: ${d.style}`;
    $('inMapW').value = S.mapW;
    $('inMapH').value = S.mapH;
    renderMapColors();
    drawMap();
    saveLastDesign();       /* D4: remember this design for optional restore */
  }

  function drawMap() {
    const d = S.map;
    if (!d) return;
    const view = buildViewGrid(d, S.mapW, S.mapH);
    // canvas sizing: pick cell size to fit reasonably
    const cell = clamp(Math.floor(700 / S.mapW), 3, 22);
    const st = {
      W: S.mapW, H: S.mapH,
      palette: S.mapColors,
      grid: view,
    };
    renderWeavingMap($('mapCanvas'), st, cell);
    renderLegend(view);
  }

  /* downsample the master knot grid to the chosen map resolution.
     Uses a center sample: a knot map must keep thin motif lines that a
     majority-vote blur would erase (a 1-knot outline vanishes when blurred). */
  function buildViewGrid(d, W, H) {
    const out = new Uint8Array(W * H);
    for (let y = 0; y < H; y++) {
      const sy = Math.min(d.H - 1, Math.floor((y + 0.5) * d.H / H));
      for (let x = 0; x < W; x++) {
        const sx = Math.min(d.W - 1, Math.floor((x + 0.5) * d.W / W));
        out[y * W + x] = d.grid[sy * d.W + sx];
      }
    }
    return out;
  }

  let mapDrawScheduled = false;
  function drawMapSoon() {
    /* coalesce live color-picker events into one redraw per frame */
    if (mapDrawScheduled) return;
    mapDrawScheduled = true;
    requestAnimationFrame(() => { mapDrawScheduled = false; drawMap(); });
  }

  /* ---- D2/D3: yarn dots (native-picker pattern, Android-safe) ---- */
  function makeYarnDot(i) {
    const c = S.mapColors[i];
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'swatch';
    b.style.background = c;
    b.dataset.name = (i + 1) + '';
    b.title = `${i + 1} — ${c.toUpperCase()} (${T().original}: ${S.origin[i] ? S.origin[i].toUpperCase() : ''})`;
    /* direct native <input type=color> overlay on EVERY yarn: a real tap
       always opens the system picker preloaded with the yarn's CURRENT
       color, so a saved colorway can be adjusted further. Restoring the
       original is one tap away: the Original chip or the Reset button.
       (A real tap on the overlay opens the picker on desktop AND Android —
       programmatic clicks on hidden inputs silently fail on mobile.) */
    const inp = document.createElement('input');
    inp.type = 'color';
    inp.value = c;
    inp.setAttribute('aria-label', (i + 1) + ' — ' + c.toUpperCase());
    inp.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;'
      + 'opacity:0;border:none;padding:0;margin:0;cursor:pointer;';
    inp.addEventListener('input', () => {       // live preview while choosing
      S.mapColors[i] = inp.value;
      S.activeCw = null;                        // unsaved edit (D3)
      b.style.background = inp.value;
      drawMapSoon();
    });
    inp.addEventListener('change', () => {      // final selection
      S.mapColors[i] = inp.value;
      S.activeCw = null;                        // unsaved edit (D3)
      drawMapSoon();
      renderMapColors();                        // rebuild: labels + chips
      toast(T().toastColor);
    });
    b.appendChild(inp);
    return b;
  }

  function renderMapColors() {
    const box = $('mapSwatches');
    box.innerHTML = '';
    if (!S.roles) {                    /* safety fallback: flat row */
      for (let i = 0; i < S.mapColors.length; i++) box.appendChild(makeYarnDot(i));
      return;
    }
    const groups = [
      ['background', S.roles.background],
      ['central', S.roles.central],
      ['secondary', S.roles.secondary],
      ['border', S.roles.border],
      ['accent', S.roles.accent],
    ];
    groups.forEach(([gk, codes]) => {
      const list = (codes || []).filter((c) => c >= 0 && c < 8);
      if (!list.length) return;
      const row = document.createElement('div');
      row.className = 'cg-row';
      row.dataset.group = gk;
      const lbl = document.createElement('div');
      lbl.className = 'cg-label';
      const name = T()['group' + gk[0].toUpperCase() + gk.slice(1)] || gk;
      lbl.textContent = `${name} · ${list.map((c) => c + 1).join(', ')}`;
      row.appendChild(lbl);
      const dots = document.createElement('div');
      dots.className = 'cg-dots';
      list.forEach((c) => dots.appendChild(makeYarnDot(c)));
      row.appendChild(dots);
      box.appendChild(row);
    });
    /* reset-to-original: restores every yarn of THIS design in one tap */
    const anyEdited = S.mapColors.some((c, i) => c !== S.origin[i]);
    const rb = document.createElement('button');
    rb.type = 'button';
    rb.id = 'btnResetColors';
    rb.className = 'btn2 cg-reset';
    rb.textContent = T().resetColors;
    rb.disabled = !anyEdited;
    rb.addEventListener('click', () => {
      S.mapColors = S.origin.slice();
      S.activeCw = 'origin';
      drawMap();
      renderMapColors();
      toast(T().toastReset);
    });
    box.appendChild(rb);
    renderCwRow();          /* D3: keep the colorway chips in sync */
  }

  /* ---- D3: saved colorways of the current design (session-only) ---- */
  function renderCwRow() {
    const row = $('cwRow');
    if (!row) return;
    row.innerHTML = '';
    if (!S.roles) { row.hidden = true; return; }
    row.hidden = false;
    const t = T();
    const title = document.createElement('div');
    title.className = 'cw-title';
    title.textContent = t.cwTitle;
    row.appendChild(title);
    const chips = document.createElement('div');
    chips.className = 'cw-chips';
    chips.appendChild(cwChip({ id: 'origin', name: t.cwOriginalName, colors: S.origin, isOrigin: true }));
    S.colorways.forEach((cw) => chips.appendChild(cwChip(cw)));
    row.appendChild(chips);
    const actions = document.createElement('div');
    actions.className = 'cw-actions';
    const save = document.createElement('button');
    save.type = 'button';
    save.className = 'btn2 cw-btn';
    save.textContent = t.cwSave;
    save.addEventListener('click', saveColorway);
    actions.appendChild(save);
    const cmp = document.createElement('button');
    cmp.type = 'button';
    cmp.className = 'btn2 cw-btn';
    cmp.textContent = t.cwCompare;
    cmp.disabled = S.colorways.length === 0;
    cmp.addEventListener('click', openCompare);
    actions.appendChild(cmp);
    if (S.activeCw === null) {
      const uns = document.createElement('span');
      uns.className = 'cw-unsaved';
      uns.textContent = '✎ ' + t.cwUnsaved;
      actions.appendChild(uns);
    }
    row.appendChild(actions);
  }

  function cwChip(cw) {
    const t = T();
    const chip = document.createElement('div');
    chip.className = 'cw-chip' + (S.activeCw === cw.id ? ' active' : '');
    const dots = document.createElement('div');
    dots.className = 'cw-dots';
    cw.colors.slice(0, 6).forEach((c) => {
      const d = document.createElement('span');
      d.className = 'cw-dot';
      d.style.background = c;
      dots.appendChild(d);
    });
    chip.appendChild(dots);
    const nm = document.createElement('span');
    nm.className = 'cw-name';
    nm.textContent = cw.name;
    chip.appendChild(nm);
    chip.addEventListener('click', () => applyColorway(cw.id));
    if (cw.isOrigin) {
      chip.title = t.cwProtected;             /* protected: no rename/delete */
    } else {
      const tools = document.createElement('div');
      tools.className = 'cw-tools';
      const ren = document.createElement('button');
      ren.type = 'button';
      ren.className = 'cw-tool';
      ren.textContent = '✎';
      ren.title = t.cwRename;
      ren.setAttribute('aria-label', t.cwRename);
      ren.addEventListener('click', (e) => { e.stopPropagation(); renameColorway(cw.id); });
      const del = document.createElement('button');
      del.type = 'button';
      del.className = 'cw-tool cw-del';
      del.textContent = '✕';
      del.title = t.cwDelete;
      del.setAttribute('aria-label', t.cwDelete);
      del.addEventListener('click', (e) => { e.stopPropagation(); deleteColorway(cw.id); });
      tools.appendChild(ren);
      tools.appendChild(del);
      chip.appendChild(tools);
    }
    return chip;
  }

  function saveColorway() {
    const t = T();
    S.cwSeq += 1;
    const cw = {
      id: 'cw' + Date.now().toString(36) + '_' + S.cwSeq,
      name: t.cwDefault + ' ' + S.cwSeq,
      colors: S.mapColors.slice(),
    };
    S.colorways.push(cw);
    S.activeCw = cw.id;
    persistCw();            /* D4 */
    renderMapColors();      /* re-arm picker overlays at saved colors */
    toast(t.toastCwSaved);
  }

  function applyColorway(id) {
    if (id === 'origin') {
      S.mapColors = S.origin.slice();
    } else {
      const cw = S.colorways.find((c) => c.id === id);
      if (!cw) return;
      S.mapColors = cw.colors.slice();
    }
    S.activeCw = id;
    drawMap();
    renderMapColors();
    toast(T().toastCwApplied);
  }

  function renameColorway(id) {
    const cw = S.colorways.find((c) => c.id === id);
    if (!cw) return;
    const name = prompt(T().cwRename, cw.name);
    if (name === null) return;               /* cancelled */
    const v = name.trim();
    if (v) {
      cw.name = v;
      persistCw();            /* D4 */
    }
    renderCwRow();
  }

  function deleteColorway(id) {
    S.colorways = S.colorways.filter((c) => c.id !== id);
    if (S.activeCw === id) S.activeCw = null;   /* colors stay, marked unsaved */
    persistCw();            /* D4 */
    renderCwRow();
    toast(T().toastCwDeleted);
  }

  /* side-by-side comparison: same view grid, different palettes */
  function openCompare() {
    if (!S.colorways.length) return;
    let ov = $('cwCompare');
    if (!ov) {
      ov = document.createElement('div');
      ov.id = 'cwCompare';
      ov.className = 'cw-compare hidden';
      document.body.appendChild(ov);
    }
    const t = T();
    const view = buildViewGrid(S.map, S.mapW, S.mapH);
    const twoCol = window.innerWidth >= 720;
    const cols = twoCol ? Math.min(2, S.colorways.length + 1) : 1;
    const cell = clamp(Math.floor((twoCol ? 380 : 300) / S.mapW), 1, 8);
    const variants = [{ id: 'origin', name: t.cwOriginalName, colors: S.origin }]
      .concat(S.colorways);
    ov.innerHTML = '';
    const card = document.createElement('div');
    card.className = 'cw-compare-card';
    const head = document.createElement('div');
    head.className = 'cw-compare-head';
    const h = document.createElement('h3');
    h.textContent = t.compareTitle;
    head.appendChild(h);
    const close = document.createElement('button');
    close.type = 'button';
    close.className = 'btn2';
    close.textContent = '✕';
    close.setAttribute('aria-label', 'Close');
    close.addEventListener('click', () => ov.classList.add('hidden'));
    head.appendChild(close);
    card.appendChild(head);
    const grid = document.createElement('div');
    grid.className = 'cw-compare-grid cols' + cols;
    variants.forEach((v) => {
      const item = document.createElement('div');
      item.className = 'cw-compare-item' + (S.activeCw === v.id ? ' current' : '');
      const cv = document.createElement('canvas');
      renderWeavingMap(cv, { W: S.mapW, H: S.mapH, palette: v.colors, grid: view }, cell);
      cv.addEventListener('click', () => { applyColorway(v.id); ov.classList.add('hidden'); });
      item.appendChild(cv);
      const nm = document.createElement('div');
      nm.className = 'cw-compare-name';
      nm.textContent = v.name;
      item.appendChild(nm);
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'btn2 cw-compare-select';
      btn.textContent = S.activeCw === v.id ? t.cwCurrent : t.cwSelect;
      btn.disabled = S.activeCw === v.id;
      btn.addEventListener('click', () => { applyColorway(v.id); ov.classList.add('hidden'); });
      item.appendChild(btn);
      grid.appendChild(item);
    });
    card.appendChild(grid);
    ov.appendChild(card);
    ov.classList.remove('hidden');
  }

  function renderLegend(view) {
    const counts = [0, 0, 0, 0, 0, 0, 0, 0];
    for (let i = 0; i < view.length; i++) counts[view[i]]++;
    const total = view.length;
    const box = $('legend');
    box.innerHTML = counts.map((n, i) => n
      ? `<div class="legend-item"><span class="legend-dot" style="background:${S.mapColors[i]}"></span>
         <span>${i + 1} — ${S.mapColors[i].toUpperCase()}</span><small>${Math.round(n / total * 100)}%</small></div>`
      : '').join('');
  }

  $('btnMapSize').addEventListener('click', () => {
    S.mapW = clamp(+$('inMapW').value || 48, 8, 180);
    S.mapH = clamp(+$('inMapH').value || 72, 8, 180);
    $('inMapW').value = S.mapW; $('inMapH').value = S.mapH;
    drawMap();
    const t = T();
    $('mapSub').textContent = `${t.gridLbl}: ${S.mapW}×${S.mapH} ${t.phKnots} • ${t.patternLab}: ${S.map.style}`;
    toast(t.toastApplied);
  });

  $('btnPng').addEventListener('click', () => {
    const d = S.map;
    const view = buildViewGrid(d, S.mapW, S.mapH);
    const cell = Math.max(6, Math.min(30, Math.floor(1400 / S.mapW)));
    const st = { W: S.mapW, H: S.mapH, palette: S.mapColors, grid: view };
    const cv = document.createElement('canvas');
    renderWeavingMap(cv, st, cell);
    const fail = () => toast(S.lang === 'fa' ? 'دانلود ناموفق بود — دوباره کوشش کنید'
                                             : 'Download failed — please try again');
    cv.toBlob((blob) => {
      if (!blob) { fail(); return; }
      downloadBlob(`negaar-map-${S.mapW}x${S.mapH}.png`, blob,
        () => toast(T().toastPng), fail);
    }, 'image/png');
  });

  $('btnCsv').addEventListener('click', () => {
    const d = S.map;
    const view = buildViewGrid(d, S.mapW, S.mapH);
    const st = { W: S.mapW, H: S.mapH, palette: S.mapColors, grid: view };
    const csv = exportCsv(st, S.lang);
    const fail = () => toast(S.lang === 'fa' ? 'دانلود ناموفق بود — دوباره کوشش کنید'
                                             : 'Download failed — please try again');
    downloadBlob(`negaar-chart-${S.mapW}x${S.mapH}.csv`,
      new Blob([csv], { type: 'text/csv;charset=utf-8' }),
      () => toast(T().toastCsv), fail);
  });

  /* ================= toast ================= */
  let toastTimer = null;
  function toast(msg) {
    const el = $('toast');
    el.textContent = msg;
    el.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove('show'), 1800);
  }

  /* ================= init ================= */
  buildSelects();
  applyLang();
  showTab('design');
  offerRestore();           /* D4: optional restore of the last design */
})();
