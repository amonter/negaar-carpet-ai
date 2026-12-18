/* M2 — export_synthetic.js
   Runs the REAL v1 engines (engine/patterns/render) and emits a labeled
   synthetic dataset of 64x64 knot-grid tiles + reference carpets.
   Provenance: every tile records generator seed + source carpet. */
'use strict';
const fs = require('fs');
const path = require('path');
const VM = require('vm');

const ROOT = path.join(__dirname, '..');
const OUT = path.join(ROOT, 'dataset-synthetic');
const sandbox = { console, window: {}, Uint8Array, Math, Date, JSON };
VM.createContext(sandbox);
for (const f of ['engine.js', 'patterns.js', 'render.js']) {
  const p = path.join(ROOT, '..', f);
  VM.runInContext(fs.readFileSync(p, 'utf8'), sandbox, { filename: f });
}

/* style -> documented symmetry approximation + family (metadata, not measured) */
const STYLE_META = {
  gul:       { symmetry: 'p4m', family: 'traditional', region: 'turkmen-afghan' },
  filpai:    { symmetry: 'p4m', family: 'traditional', region: 'herat' },
  boteh:     { symmetry: 'p1',  family: 'traditional', region: 'kerman-influenced' },
  lachak:    { symmetry: 'p4m', family: 'traditional', region: 'city-workshop' },
  herati:    { symmetry: 'p4',  family: 'traditional', region: 'herat' },
  geometric: { symmetry: 'p4m', family: 'traditional', region: 'nomadic' },
  modern:    { symmetry: 'p1',  family: 'modern',       region: 'contemporary' },
  kilim:     { symmetry: 'pmm', family: 'traditional',  region: 'flatweave-tradition' },
  bam:       { symmetry: 'p1',  family: 'modern',       region: 'contemporary' },
  floral:    { symmetry: 'p1',  family: 'modern',       region: 'contemporary' },
};
const STYLES = Object.keys(STYLE_META);
const PALS = ['traditional', 'gulred', 'sistani', 'baluchi', 'modern', 'moderncool', 'pastel'];
const TILE = 64;
const CARPETS_PER_STYLE = 24;      // quality over quantity
const MAX_CROPS_PER_CARPET = 4;

fs.rmSync(OUT, { recursive: true, force: true });
fs.mkdirSync(path.join(OUT, 'tiles'), { recursive: true });
fs.mkdirSync(path.join(OUT, 'reference_carpets'), { recursive: true });

function mulberry(seed) { return VM.runInContext(`makeRng(${seed >>> 0})`, sandbox); }

/* extract a 64x64 crop from the carpet interior (skips border bands) */
function interiorCrops(state, rng, want) {
  const b = VM.runInContext(`borderLayout(${state.W},${state.H},makeRng(${state.seed ^ 0x9e37}))`, sandbox);
  const inset = b.T + b.M + b.I + 2;
  const fw = state.W - 2 * inset, fh = state.H - 2 * inset;
  if (fw < TILE || fh < TILE) return [];
  const crops = [];
  const tries = want * 6;
  const taken = [];
  for (let t = 0; t < tries && crops.length < want; t++) {
    const x0 = inset + Math.floor(rng() * (fw - TILE));
    const y0 = inset + Math.floor(rng() * (fh - TILE));
    if (taken.some(([tx, ty]) => Math.abs(tx - x0) < 20 && Math.abs(ty - y0) < 20)) continue;
    taken.push([x0, y0]);
    const buf = Buffer.alloc(TILE * TILE);
    for (let y = 0; y < TILE; y++)
      for (let x = 0; x < TILE; x++)
        buf[y * TILE + x] = state.grid[(y0 + y) * state.W + (x0 + x)];
    crops.push({ x0, y0, buf });
  }
  return crops;
}

const rows = [];
const manifest = { format: 'knot-grid-v1', tile: TILE, created: new Date().toISOString(),
  generator: 'v1 engines (engine.js/patterns.js/render.js), unmodified',
  count_tiles: 0, count_carpets: 0, styles: {} };
let carpetN = 0, tileN = 0;

for (const style of STYLES) {
  const meta = STYLE_META[style];
  manifest.styles[style] = { ...meta, carpets: 0, tiles: 0 };
  for (let i = 0; i < CARPETS_PER_STYLE; i++) {
    const seed = (0xC0FFEE ^ (carpetN * 2654435761)) >>> 0;
    const rng = mulberry(seed);
    const sizeCm = [[80, 120], [100, 150], [120, 180], [70, 110]][i % 4];
    const complexity = 0.35 + 0.55 * rng();
    const paletteKind = PALS[Math.floor(rng() * PALS.length)];
    const desc = ['', 'red', 'blue and cream', 'gold', 'green', 'brown', 'dark'][Math.floor(rng() * 7)];
    const state = VM.runInContext(
      `generateDesign({seed:${seed},sizeCm:${JSON.stringify(sizeCm)},complexity:${complexity.toFixed(3)},paletteKind:'${paletteKind}',desc:'${desc}',style:'${style}'})`, sandbox);
    carpetN++;
    const carpetId = `syn-carpet-${style}-${String(i).padStart(3, '0')}`;
    // reference full carpet (palette + grid for viz)
    fs.writeFileSync(path.join(OUT, 'reference_carpets', carpetId + '.json'), JSON.stringify({
      id: carpetId, style, seed, W: state.W, H: state.H, kpsi: state.kpsi,
      palette: state.palette, sizeCm, complexity: +complexity.toFixed(3), paletteKind,
      grid_b64: Buffer.from(state.grid).toString('base64'),
    }));
    manifest.styles[style].carpets++;
    manifest.count_carpets++;

    const crops = interiorCrops(state, rng, MAX_CROPS_PER_CARPET);
    for (const c of crops) {
      const tileId = `syn-${style}-${String(tileN).padStart(5, '0')}`;
      fs.writeFileSync(path.join(OUT, 'tiles', tileId + '.bin'), c.buf);
      rows.push([
        tileId, style, meta.family, meta.symmetry, meta.region,
        paletteKind, carpetId, c.x0, c.y0, seed, complexity.toFixed(3), desc,
        state.palette.join('|'), state.W, state.H,
      ].join(','));
      tileN++;
      manifest.styles[style].tiles++;
      manifest.count_tiles++;
    }
  }
}

fs.writeFileSync(path.join(OUT, 'labels.csv'),
  'tile_id,style,family,symmetry,region,palette_kind,source_carpet,crop_x,crop_y,carpet_seed,complexity,desc_hint,palette_hex,carpet_W,carpet_H\n' + rows.join('\n') + '\n');
fs.writeFileSync(path.join(OUT, 'manifest.json'), JSON.stringify(manifest, null, 2));
console.log(`exported ${manifest.count_tiles} tiles from ${manifest.count_carpets} carpets across ${STYLES.length} styles`);
for (const s of STYLES) console.log(`  ${s}: ${manifest.styles[s].tiles} tiles`);
