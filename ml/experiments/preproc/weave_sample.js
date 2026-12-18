// Headless harness: run NEGAAR v1's ACTUAL engine (engine.js + patterns.js +
// render.js) without a browser, to produce authentic weaving-map samples.
// Read-only with respect to v1 files — nothing in v1 is modified.
const fs = require('fs');
const path = require('path');
const ROOT = path.join(process.env.HOME, 'negaar-carpet-ai');
const src = ['engine.js', 'patterns.js', 'render.js']
  .map(f => fs.readFileSync(path.join(ROOT, f), 'utf8'))
  .join('\n');
const factory = new Function(`
  ${src}
  return { generateDesign, createMap, exportCsv, PALETTES };
`);
const api = factory();

// same center-sample downsample the app uses (app.js buildViewGrid)
function buildViewGrid(d, W, H) {
  const g = d.grid || d.cells;
  const out = new Array(W * H);
  for (let y = 0; y < H; y++) {
    const sy = Math.min(d.H - 1, Math.floor((y + 0.5) * d.H / H));
    for (let x = 0; x < W; x++) {
      const sx = Math.min(d.W - 1, Math.floor((x + 0.5) * d.W / W));
      out[y * W + x] = g[sy * d.W + sx];
    }
  }
  return out;
}

const jobs = [
  { name: 'herati_traditional', seed: 424242, style: 'herati',
    paletteKind: 'traditional', desc: 'red herati carpet with indigo border',
    sizeCm: [200, 300], complexity: 0.55 },
  { name: 'modern_bold', seed: 777001, style: 'modern',
    paletteKind: 'modern', desc: 'teal and orange modern carpet',
    sizeCm: [170, 240], complexity: 0.35 },
];
const results = [];
for (const j of jobs) {
  const d = api.generateDesign({ seed: j.seed, sizeCm: j.sizeCm,
    complexity: j.complexity, paletteKind: j.paletteKind, desc: j.desc,
    style: j.style });
  const W = 48, H = 64;
  const grid = buildViewGrid(d, W, H);
  const state = { W, H, palette: d.palette, grid };
  results.push({
    name: j.name, master: { W: d.W, H: d.H }, view: { W, H },
    style: d.style, palette: d.palette, grid: Array.from(grid),
    csv_en: api.exportCsv(state, 'en'),
    csv_fa: api.exportCsv(state, 'fa'),
  });
}
console.log(JSON.stringify(results));
