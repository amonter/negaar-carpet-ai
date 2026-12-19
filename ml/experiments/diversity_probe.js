// Diversity measurement: 8 seeds per style, same size/complexity.
// Reports unique-grid count + mean pairwise pixel difference per style.
const fs = require('fs');
const path = require('path');
const ROOT = path.join(process.env.HOME, 'negaar-carpet-ai');
const src = ['engine.js', 'patterns.js', 'render.js']
  .map(f => fs.readFileSync(path.join(ROOT, f), 'utf8')).join('\n');
const api = new Function(`\n${src}\n;return { generateDesign };`)();

const STYLES = ['gul', 'filpai', 'herati', 'geometric', 'boteh', 'lachak', 'kilim', 'modern', 'bam', 'floral'];
const N = 8;
const report = {};
for (const style of STYLES) {
  const grids = [];
  for (let i = 0; i < N; i++) {
    const d = api.generateDesign({
      seed: (1000 + i * 7919) >>> 0,       // varied seeds
      sizeCm: [200, 300], complexity: 0.55,
      paletteKind: 'traditional', desc: 'red carpet with indigo border',
      style,
    });
    grids.push(d.grid);
  }
  let identical = 0, diffSum = 0, pairs = 0;
  for (let a = 0; a < N; a++) for (let b = a + 1; b < N; b++) {
    let same = 0;
    for (let k = 0; k < grids[a].length; k++) if (grids[a][k] === grids[b][k]) same++;
    const diff = 1 - same / grids[a].length;
    if (diff === 0) identical++;
    diffSum += diff; pairs++;
  }
  report[style] = {
    unique_grids: new Set(grids.map(g => g.join(','))).size,
    identical_pairs: identical,
    mean_pixel_difference: +(diffSum / pairs).toFixed(3),
  };
}
console.log(JSON.stringify(report, null, 1));