// Dump 12 designs (4 styles x 3 seeds) as JSON for the diversity sheet.
const fs = require('fs');
const path = require('path');
const ROOT = path.join(process.env.HOME, 'negaar-carpet-ai');
const src = ['engine.js', 'patterns.js', 'render.js']
  .map(f => fs.readFileSync(path.join(ROOT, f), 'utf8')).join('\n');
const api = new Function(`\n${src}\n;return { generateDesign };`)();
const out = [];
for (const style of ['gul', 'filpai', 'herati', 'geometric']) {
  for (let i = 0; i < 3; i++) {
    const d = api.generateDesign({
      seed: (1000 + i * 7919) >>> 0, sizeCm: [200, 300],
      complexity: 0.55, paletteKind: 'traditional', desc: 'red carpet', style,
    });
    const g = Array.from(d.grid);
    const bad = g.filter(v => v < 0 || v > 7).length;
    console.error(`${style} seed${1000 + i * 7919}: W=${d.W} H=${d.H} palette=${d.palette.length} badIdx=${bad}`);
    out.push({ style, seed: 1000 + i * 7919, W: d.W, H: d.H, palette: d.palette, grid: g });
  }
}
fs.writeFileSync('/tmp/div_grids.json', JSON.stringify(out));
console.log('written', out.length, 'designs');