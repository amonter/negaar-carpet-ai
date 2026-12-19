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

  /* ================= weaving map ================= */
  function openMap(d, opts = {}) {
    const prev = S.map;
    S.map = d;
    // reset yarn colors when a different design is opened
    if (!S.mapColors || !prev || prev.id !== d.id || S.origin.length !== d.palette.length) {
      S.mapColors = d.palette.slice();
    }
    S.origin = d.palette.slice();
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

  function renderMapColors() {
    const box = $('mapSwatches');
    box.innerHTML = '';
    S.mapColors.forEach((c, i) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'swatch';
      b.style.background = c;
      b.dataset.name = (i + 1) + '';
      const isOriginal = S.origin[i] && c === S.origin[i];
      b.title = `${i + 1} — ${c.toUpperCase()} (${T().original}: ${S.origin[i] ? S.origin[i].toUpperCase() : ''})`;
      if (isOriginal) {
        /* direct native <input type=color> overlay: a real tap on the swatch
           opens the system picker on desktop AND Android (no programmatic
           click on a hidden input — that path silently fails on mobile).
           position:relative on .swatch anchors the overlay. */
        const inp = document.createElement('input');
        inp.type = 'color';
        inp.value = c;
        inp.setAttribute('aria-label', (i + 1) + ' — ' + c.toUpperCase());
        inp.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;'
          + 'opacity:0;border:none;padding:0;margin:0;cursor:pointer;';
        inp.addEventListener('input', () => {       // live preview while choosing
          S.mapColors[i] = inp.value;
          b.style.background = inp.value;
          b.dataset.name = (i + 1) + '';
          drawMapSoon();
        });
        inp.addEventListener('change', () => {      // final selection
          S.mapColors[i] = inp.value;
          drawMapSoon();
          renderMapColors();                        // rebuild: overlay now = edited state
          toast(T().toastColor);
        });
        b.appendChild(inp);
      } else {
        /* edited yarn: tap resets to the original color (unchanged behavior) */
        b.addEventListener('click', () => {
          S.mapColors[i] = S.origin[i];
          drawMap();
          renderMapColors();
          toast(T().toastReset);
        });
      }
      box.appendChild(b);
    });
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
})();
