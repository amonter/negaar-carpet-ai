/* NEGAAR Carpet AI — pattern generators: each fills a W×H knot grid */
'use strict';

/* ---------- shared small helpers ---------- */
function stepDiamond(ctx, x, y, rx, ry, c) {
  // filled diamond via symmetry decisions — crisp on coarse grids
  for (let dy = -ry; dy <= ry; dy++) {
    for (let dx = -rx; dx <= rx; dx++) {
      if (Math.abs(dx) / (rx + 0.5) + Math.abs(dy) / (ry + 0.5) <= 1) {
        ctx.set(x + dx, y + dy, c);
      }
    }
  }
}

function outlineDiamond(ctx, cx, cy, rx, ry, c) {
  for (let dy = -ry; dy <= ry; dy++) {
    for (let dx = -rx; dx <= rx; dx++) {
      const d = Math.abs(dx) / (rx + 0.5) + Math.abs(dy) / (ry + 0.5);
      if (d <= 1 && d > 0.62) ctx.set(cx + dx, cy + dy, c);
    }
  }
}

function stemLine(ctx, x0, y0, x1, y1, c, w) {
  // crude but sturdy line — fine for knot grids
  const dx = x1 - x0, dy = y1 - y0;
  const n = Math.max(Math.abs(dx), Math.abs(dy)) * 2 + 1;
  for (let i = 0; i <= n; i++) {
    const t = i / n;
    const px = Math.round(x0 + dx * t), py = Math.round(y0 + dy * t);
    for (let o = 0; o < w; o++) {
      ctx.set(px, py + o, c);
      if (w > 1) ctx.set(px, py - o, c);
    }
  }
}

/* structural variant picker — the diversity backbone for all generators */
function pick(rng, arr) { return arr[Math.floor(rng() * arr.length)]; }

/* ---------- 1. AFGHAN GUL ---------- */
function genGul(m, rng) {
  const { W, H } = m;
  fillField(m, 0);
  /* structural variants: lattice arrangement + gul interior + extras */
  const variant = pick(rng, ['staggered', 'aligned', 'diagonal']);
  const interior = pick(rng, ['cross', 'ring', 'dots']);
  const withHooks = rng() < 0.6;
  const withMinor = rng() < 0.7;
  const cols = Math.max(1, Math.round(W / f(34)));
  const rows = Math.max(1, Math.round(H / f(40)));
  const gw = Math.floor(W / cols), gh = Math.floor(H / rows);
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      let cx = gw * c + gw / 2;
      if (variant === 'staggered') cx += (r % 2 ? gw / 2 : 0);
      if (variant === 'diagonal') cx += (r % 2 ? gw / 2 : 0) + (c % 2 ? gw / 4 : 0);
      const cy = gh * r + gh / 2;
      const R = Math.min(gw, gh) * (0.24 + rng() * 0.14);
      if (interior === 'cross') {
        outlineDiamond(ctx, cx, cy, R, R, 4);
        outlineDiamond(ctx, cx, cy, R * 0.62, R * 0.62, 2);
        stepDiamond(ctx, cx, cy, Math.max(1, R * 0.2), Math.max(1, R * 0.2), 3);
      } else if (interior === 'ring') {
        outlineDiamond(ctx, cx, cy, R, R, 4);
        outlineDiamond(ctx, cx, cy, R * 0.75, R * 0.75, 3);
        outlineDiamond(ctx, cx, cy, R * 0.5, R * 0.5, 2);
      } else {
        outlineDiamond(ctx, cx, cy, R, R, 4);
        stepDiamond(ctx, cx, cy, Math.max(1, R * 0.16), Math.max(1, R * 0.16), 3);
        stepDiamond(ctx, cx - R * 0.4, cy, 1, 1, 2);
        stepDiamond(ctx, cx + R * 0.4, cy, 1, 1, 2);
        stepDiamond(ctx, cx, cy - R * 0.4, 1, 1, 2);
        stepDiamond(ctx, cx, cy + R * 0.4, 1, 1, 2);
      }
      if (withHooks) {
        for (let a = 0; a < 4; a++) {
          const s = a < 2 ? -1 : 1;
          const tx = cx + (a % 2 ? s * R * 0.95 : 0);
          const ty = cy + (a < 2 ? 0 : s * R * 0.95);
          ctx.set(tx, ty, 4);
          ctx.set(tx + (a % 2 ? s : 0), ty + (a < 2 ? s : 0), 2);
        }
      }
    }
  }
  if (withMinor) {
    for (let r = 0; r < rows; r++) {
      const cy = gh * r;
      for (let c = 0; c < cols; c++) {
        let cx = gw * c + gw / 2 + (r % 2 ? 0 : gw / 2);
        if (variant === 'diagonal') cx += (r % 2 ? 0 : gw / 4);
        stepDiamond(ctx, cx, cy, 2, 2, 5);
        ctx.set(cx, cy - 2, 5);
      }
    }
  }
}

/* ---------- 2. FILPAI (elephant foot) ---------- */
function genFilpai(m, rng) {
  const { W, H } = m;
  fillField(m, 1);
  const variant = pick(rng, ['aligned', 'staggered']);
  const form = pick(rng, ['hooks', 'rays', 'ring']);
  const connect = rng() < 0.5;            // vertical connector line between medallions
  const cols = Math.max(1, Math.round(W / f(38)));
  const rows = Math.max(1, Math.round(H / f(38)));
  const gw = Math.floor(W / cols), gh = Math.floor(H / rows);
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const cx = gw * c + gw / 2 + (variant === 'staggered' && r % 2 ? gw / 2 : 0);
      const cy = gh * r + gh / 2;
      const R = Math.min(gw, gh) * (0.28 + rng() * 0.14);
      outlineDiamond(ctx, cx, cy, R, R, 3);
      outlineDiamond(ctx, cx, cy, R * 0.55, R * 0.55, 4);
      if (form === 'hooks') {
        stepDiamond(ctx, cx, cy, Math.max(1, R * 0.18), Math.max(1, R * 0.18), 0);
        for (let k = 1; k <= 2; k++) {
          ctx.set(cx + R + k, cy, 3);
          ctx.set(cx - R - k, cy, 3);
          ctx.set(cx, cy + R + k, 3);
          ctx.set(cx, cy - R - k, 3);
        }
      } else if (form === 'rays') {
        stepDiamond(ctx, cx, cy, Math.max(1, R * 0.15), Math.max(1, R * 0.15), 0);
        for (let k = 1; k <= 3; k++) {       // long stepped rays to the points
          ctx.set(cx + R + k, cy, 3); ctx.set(cx - R - k, cy, 3);
          ctx.set(cx, cy + R + k, 3); ctx.set(cx, cy - R - k, 3);
          ctx.set(cx + R + k, cy - k, 3); ctx.set(cx - R - k, cy + k, 3);
          ctx.set(cx + R + k, cy + k, 3); ctx.set(cx - R - k, cy - k, 3);
        }
      } else {
        outlineDiamond(ctx, cx, cy, R * 0.3, R * 0.3, 0);   // inner ring, no hooks
        stepDiamond(ctx, cx, cy, 1, 1, 0);
      }
      if (connect && r < rows - 1) {          // lattice connector (classic filpai)
        for (let yy = cy + R; yy < cy + gh - R && yy < H - 3; yy++) ctx.set(cx, Math.round(yy), 3);
      }
    }
  }
}

/* ---------- 3. BOTEH (paisley) ---------- */
function genBoteh(m, rng) {
  const { W, H } = m;
  fillField(m, 2);
  const n = Math.max(2, Math.round((W * H) / f(900)));
  for (let i = 0; i < n; i++) {
    const bx = Math.floor(rng() * W), by = Math.floor(rng() * H);
    const flip = rng() < 0.5 ? 1 : -1;
    const dir = rng() < 0.5 ? 1 : -1;
    // teardrop body
    for (let r = 0; r < f(9); r++) {
      const wRow = Math.round(f(7) * Math.sin(Math.PI * (r / f(9)) * 0.9 + 0.1));
      for (let dx = -wRow; dx <= wRow; dx++) {
        ctx.set(bx + dx * dir, by + r * (dir > 0 ? 1 : -1), 3);
      }
    }
    // curl tip
    stemLine(ctx, bx, by - f(3) * dir, bx + f(4) * dir, by - f(8) * dir, 4, 1);
    // tiny flower beside some botehs
    if (rng() < 0.4) {
      stepDiamond(ctx, bx + f(6) * -dir, by + f(6) * dir, 1, 1, 5);
    }
  }
}

/* ---------- 4. LACHAK-TORANJ (medallion) ---------- */
function genLachak(m, rng) {
  const { W, H } = m;
  fillField(m, 2);
  const cx = W / 2, cy = H / 2;
  const R = Math.min(W, H) * (0.22 + rng() * 0.08);
  // toranj: layered stepped medallion
  stepDiamond(ctx, cx, cy, R, R * 1.25, 3);
  outlineDiamond(ctx, cx, cy, R * 0.8, R, 4);
  outlineDiamond(ctx, cx, cy, R * 0.5, R * 0.62, 2);
  stepDiamond(ctx, cx, cy, Math.max(1, R * 0.16), Math.max(1, R * 0.2), 3);
  // pendants top & bottom
  for (const s of [-1, 1]) {
    for (let k = 0; k < f(6); k++) {
      const rr = Math.max(1, (f(5) - k) * 0.5);
      stepDiamond(ctx, cx, cy + s * (R * 1.25 + k * f(3.2)), rr, rr, 4);
    }
  }
  // lachak corners
  const L = Math.min(W, H) * 0.16;
  for (const [sx, sy] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
    for (let i = 0; i <= L; i++) {
      for (let j = 0; j <= L - i; j++) {
        const px = Math.round(sx < 0 ? i : W - 1 - i);
        const py = Math.round(sy < 0 ? j : H - 1 - j);
        if (i + j > L - 2) ctx.set(px, py, 3);
      }
    }
    // small boteh inside each corner
    const bx = Math.round(sx < 0 ? L * 0.3 : W - 1 - L * 0.3);
    const by = Math.round(sy < 0 ? L * 0.3 : H - 1 - L * 0.3);
    stepDiamond(ctx, bx, by, Math.max(1, f(3)), Math.max(1, f(3)), 4);
  }
}

/* ---------- 5. HERATI (mahi) ---------- */
function genHerati(m, rng) {
  const { W, H } = m;
  fillField(m, 0);
  const variant = pick(rng, ['classic', 'leafdense', 'diagonal']);
  const pitch = pick(rng, [1, 1.2, 0.9]);
  const step = Math.max(8, Math.round(Math.min(W, H) / f(4.5) * pitch));
  const leaf = variant === 'leafdense' ? pick(rng, [0.14, 0.18]) : 0.16;
  if (variant === 'classic') {
    // rosette at every lattice node + vine stems with fish leaves between
    for (let oy = step / 2; oy < H + step; oy += step) {
      for (let ox = step / 2; ox < W + step; ox += step) {
        // rosette: concentric stepped diamonds
        outlineDiamond(ctx, ox, oy, step * 0.22, step * 0.22, 3);
        outlineDiamond(ctx, ox, oy, step * 0.13, step * 0.13, 5);
        ctx.set(ox, oy, 2);
        // fish leaves on the four diagonals
        for (const [sx, sy] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) {
          const lx = ox + sx * step * 0.3, ly = oy + sy * step * 0.3;
          stemLine(ctx, ox, oy, lx, ly, 4, 1);
          outlineDiamond(ctx, lx, ly, step * leaf, step * leaf, 3);
          ctx.set(lx, ly, 5);
        }
        // vines to the right and down neighbors with buds
        if (ox + step < W + step) {
          for (let a = 1; a < step; a++) ctx.set(ox + a, oy, 4);
          ctx.set(ox + Math.floor(step / 2), oy, 5);
        }
        if (oy + step < H + step) {
          for (let a = 1; a < step; a++) ctx.set(ox, oy + a, 4);
          ctx.set(ox, oy + Math.floor(step / 2), 5);
        }
      }
    }
  } else if (variant === 'diagonal') {
    // half-step offset rows: larger rosettes on a diagonal lattice
    for (let r = 0, oy = step / 2; oy < H + step; oy += step, r++) {
      const shift = r % 2 ? step / 2 : 0;
      for (let ox = step / 2 + shift; ox < W + step; ox += step) {
        outlineDiamond(ctx, ox, oy, step * 0.26, step * 0.26, 3);
        stepDiamond(ctx, ox, oy, Math.max(1, step * 0.1), Math.max(1, step * 0.1), 2);
        for (const [sx, sy] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) {
          const lx = ox + sx * step * 0.34, ly = oy + sy * step * 0.34;
          ctx.set(lx, ly, 5);
          ctx.set(lx + sx, ly, 5);
        }
      }
    }
  } else {
    // leaf-dense: small lozenge + fish-leaf lattice
    const fishDir = pick(rng, ['in', 'out']);
    const withRosette = rng() < 0.8;
    for (let oy = step / 2; oy < H; oy += step) {
      for (let ox = step / 2; ox < W; ox += step) {
        for (const [sx, sy] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) {
          const px = ox + sx * step * 0.22, py = oy + sy * step * 0.22;
          outlineDiamond(ctx, px, py, step * leaf, step * leaf, 3);
          stemLine(ctx, ox, oy, fishDir === 'in' ? px : px + sx * 2,
                   fishDir === 'in' ? py : py + sy * 2, 4, 1);
          ctx.set(px + sx * 2, py + sy * 2, 5);
          ctx.set(px + sx * 2, py + sy, 5);
        }
        if (withRosette) stepDiamond(ctx, ox, oy, 1, 1, 2);
      }
    }
  }
}

/* ---------- 6. GEOMETRIC LATTICE ---------- */
function genGeometric(m, rng) {
  const { W, H } = m;
  fillField(m, 6);
  const step = Math.max(10, Math.round(Math.min(W, H) / f(3.5)));
  const cross = pick(rng, ['plus', 'diagonal']);      // + or × orientation
  const node = pick(rng, ['hooks', 'solid', 'dots']); // node motif variants
  const offset = rng() < 0.4;                          // half-step second lattice
  for (let oy = step / 2; oy < H + step; oy += step) {
    for (let ox = step / 2; ox < W + step; ox += step) {
      if (cross === 'plus') {
        for (let a = -step * 0.18; a <= step * 0.18; a++) {
          ctx.set(Math.round(ox + a), Math.round(oy), 3);
          ctx.set(Math.round(ox), Math.round(oy + a), 3);
        }
      } else {
        for (let a = -step * 0.2; a <= step * 0.2; a++) {
          ctx.set(Math.round(ox + a), Math.round(oy + a), 3);
          ctx.set(Math.round(ox + a), Math.round(oy - a), 3);
        }
      }
      for (const [sx, sy] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) {
        const px = ox + sx * step * 0.3, py = oy + sy * step * 0.3;
        if (node === 'hooks') {
          outlineDiamond(ctx, px, py, step * 0.12, step * 0.12, 2);
          ctx.set(px, py, 5);
        } else if (node === 'solid') {
          stepDiamond(ctx, px, py, step * 0.1, step * 0.1, 2);
        } else {
          ctx.set(px, py, 2); ctx.set(px + sx, py, 5);
        }
      }
    }
  }
  if (offset) {                                        // secondary fine lattice
    const s2 = step * 2;
    for (let oy = s2 / 2; oy < H; oy += s2) {
      for (let ox = s2 / 2; ox < W; ox += s2) {
        ctx.set(Math.round(ox), Math.round(oy), 5);
      }
    }
  }
}

/* ---------- 7. MODERN ABSTRACT ---------- */
function genModern(m, rng) {
  const { W, H } = m;
  // smooth low-frequency value field -> ribboned flowing shapes
  const seed = rng() * 1000;
  const A1 = 0.4 + rng() * 0.5, A2 = 0.3 + rng() * 0.4, A3 = 0.2 + rng() * 0.3;
  const k1 = 2 / Math.max(W, H), k2 = 5 / Math.max(W, H), k3 = 9 / Math.max(W, H);
  const ph1 = rng() * 6.28, ph2 = rng() * 6.28, ph3 = rng() * 6.28;
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      let v =
        A1 * Math.sin(x * k1 * 6.28 + y * k1 * 3 + ph1) +
        A2 * Math.sin(x * k2 * 6.28 - y * k2 * 2.4 + ph2) +
        A3 * Math.sin(x * k3 * 4 + y * k3 * 5.2 + ph3);
      v = v / (A1 + A2 + A3);            // -1..1
      const t = (v + 1) / 2;             // 0..1
      ctx.set(x, y, Math.min(7, Math.max(0, Math.floor(t * 8))));
    }
  }
  // a few crisp accent circles to anchor the composition
  const n = 2 + Math.floor(rng() * 3);
  for (let i = 0; i < n; i++) {
    const cx = Math.floor(W * (0.2 + rng() * 0.6));
    const cy = Math.floor(H * (0.15 + rng() * 0.7));
    const r = Math.max(3, Math.min(W, H) * (0.06 + rng() * 0.09));
    for (let dy = -r; dy <= r; dy++) {
      for (let dx = -r; dx <= r; dx++) {
        if (dx * dx + dy * dy <= r * r) ctx.set(cx + dx, cy + dy, 1);
      }
    }
    for (let a = 0; a < 6.28; a += 0.12) {
      ctx.set(Math.round(cx + Math.cos(a) * (r + 2)), Math.round(cy + Math.sin(a) * (r + 2)), 6);
    }
  }
}

/* ---------- 8. KILIM STRIPES ---------- */
function genKilim(m, rng) {
  const { W, H } = m;
  let y = 0;
  while (y < H) {
    const band = Math.max(3, Math.round(H * (0.05 + rng() * 0.1)));
    const c = Math.floor(rng() * 8);
    for (let yy = y; yy < Math.min(H, y + band); yy++) {
      for (let x = 0; x < W; x++) ctx.set(x, yy, c);
    }
    // thin accent line between bands
    if (y + band < H && rng() < 0.8) {
      const ac = (c + 3) % 8;
      for (let x = 0; x < W; x++) ctx.set(x, y + band, ac);
      y += 1;
    }
    y += band;
  }
  // occasional slit-tapestry diamonds breaking the stripes
  const n = Math.floor(rng() * 3);
  for (let i = 0; i < n; i++) {
    stepDiamond(ctx, Math.floor(rng() * W), Math.floor(rng() * H), 5, 5, 1);
  }
}

/* ---------- 9. BAM (gradient mist) ---------- */
function genBam(m, rng) {
  const { W, H } = m;
  const ang = rng() * Math.PI;
  const dx = Math.cos(ang), dy = Math.sin(ang);
  const proj = [];
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) proj.push(x * dx + y * dy);
  const lo = Math.min(...proj), hi = Math.max(...proj);
  const stops = [];
  const nStops = 4 + Math.floor(rng() * 3);
  for (let i = 0; i < nStops; i++) stops.push(Math.floor(rng() * 8));
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const t = ((x * dx + y * dy) - lo) / (hi - lo);
      const idx = Math.min(nStops - 1, Math.floor(t * nStops));
      ctx.set(x, y, stops[idx]);
    }
  }
  // silk highlight: soft pale band
  const bandC = 2; // cream
  const bw = Math.max(2, Math.round(Math.min(W, H) * 0.08));
  const bStart = Math.floor((lo + (hi - lo) * (0.3 + rng() * 0.4)));
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const p = x * dx + y * dy;
      if (p >= bStart && p < bStart + bw) ctx.set(x, y, bandC);
    }
  }
}

/* ---------- 10. MODERN FLORAL ---------- */
function genFloral(m, rng) {
  const { W, H } = m;
  fillField(m, 5);
  const n = 3 + Math.floor(rng() * 4);
  for (let i = 0; i < n; i++) {
    const sx = Math.floor(W * (0.12 + rng() * 0.76));
    const sy = Math.floor(H * (0.2 + rng() * 0.7));
    // stem
    const tipY = sy - Math.round(H * (0.12 + rng() * 0.15));
    const bend = Math.round((rng() - 0.5) * W * 0.08);
    stemLine(ctx, sx, sy, sx + bend, tipY, 4, 1);
    // petals around the tip
    const pr = Math.max(2, Math.min(W, H) * (0.05 + rng() * 0.05));
    for (let a = 0; a < 6; a++) {
      const px = Math.round(sx + bend + Math.cos((a / 6) * 6.28) * pr);
      const py = Math.round(tipY + Math.sin((a / 6) * 6.28) * pr);
      stepDiamond(ctx, px, py, 1, 1, 3);
    }
    stepDiamond(ctx, sx + bend, tipY, Math.max(1, pr * 0.4), Math.max(1, pr * 0.4), 2);
    // leaves on the stem
    for (const s of [-1, 1]) {
      stepDiamond(ctx, sx + s * 2, Math.round(sy - H * 0.06), 2, 1, 4);
    }
  }
}

const GENERATORS = {
  gul: genGul, filpai: genFilpai, boteh: genBoteh, lachak: genLachak,
  herati: genHerati, geometric: genGeometric, modern: genModern,
  kilim: genKilim, bam: genBam, floral: genFloral,
};
