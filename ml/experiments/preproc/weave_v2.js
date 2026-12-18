// C2: re-emit v2 CSVs via v1's REAL exportCsv with the DEDUPED palettes.
// Grids are untouched (codes identical); only legend hexes change.
// Read-only w.r.t. v1 files. Writes weave_map_<name>_v2_{en,fa}.csv.
const fs = require('fs');
const path = require('path');
const ROOT = path.join(process.env.HOME, 'negaar-carpet-ai');
const src = ['engine.js', 'patterns.js', 'render.js']
  .map(f => fs.readFileSync(path.join(ROOT, f), 'utf8')).join('\n');
const api = new Function(`\n${src}\n;return { exportCsv };`)();

const results = JSON.parse(fs.readFileSync('/tmp/weave_out.json', 'utf8'));
const dedup = JSON.parse(fs.readFileSync('/tmp/dedup.json', 'utf8'));
const OUT = path.join(ROOT, 'ml', 'reports', 'visual_review');
for (const r of results) {
  const pal = dedup[r.name];
  if (!pal) continue;
  const state = { W: r.view.W, H: r.view.H, palette: pal, grid: r.grid };
  for (const lang of ['en', 'fa']) {
    const p = path.join(OUT, `weave_map_${r.name}_v2_${lang}.csv`);
    fs.writeFileSync(p, api.exportCsv(state, lang), 'utf8');
    console.log('wrote', p);
  }
}
