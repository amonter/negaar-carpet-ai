#!/usr/bin/env python3
"""Image QC for bulk collection — uses ONLY ffprobe (already installed, no new
libraries). Checks: file integrity (decodable), minimum resolution, brightness,
color content. Returns (ok, metrics_dict, reason)."""
import json, os, re, subprocess

MIN_SIDE = 400        # px; smaller lacks usable pattern detail
MIN_BYTES = 15000     # tiny files are thumbnails/corrupt
DARK_YAVG = 28        # mean luma 0-255; below = too dark to see pattern
MIN_SAT = 12          # average saturation; near 0 = grayscale/blank scan


def check(path):
    if not os.path.exists(path) or os.path.getsize(path) < MIN_BYTES:
        return False, {}, "file missing or too small (<15 KB)"
    # 1) decodable? dimensions?
    p = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
        capture_output=True, text=True, timeout=60)
    m = re.match(r"(\d+),(\d+)", p.stdout.strip())
    if not m:
        return False, {}, "not a decodable image"
    w, h = int(m.group(1)), int(m.group(2))
    metrics = {"w": w, "h": h}
    if min(w, h) < MIN_SIDE:
        return False, metrics, f"too small ({w}x{h}, min side {MIN_SIDE})"
    # 2) brightness + saturation via signalstats (filter must be attached)
    p2 = subprocess.run(
        ["ffprobe", "-v", "error", "-f", "lavfi",
         "-show_entries", "frame_tags=lavfi.signalstats.YAVG,lavfi.signalstats.SATAVG",
         "-of", "json", f"movie={path},signalstats"],
        capture_output=True, text=True, timeout=120)
    try:
        frames = (json.loads(p2.stdout or "{}")).get("frames") or []
        tags = (frames[0].get("tags") or {}) if frames else {}
        yavg = float(tags.get("lavfi.signalstats.YAVG", -1))
        satavg = float(tags.get("lavfi.signalstats.SATAVG", -1))
    except Exception:
        return False, metrics, "signalstats unavailable"
    if yavg < 0 or satavg < 0:
        return False, metrics, "signalstats unavailable"
    metrics["yavg"] = round(yavg, 1)
    metrics["satavg"] = round(satavg, 1)
    if yavg < DARK_YAVG:
        return False, metrics, f"too dark (YAVG={yavg:.0f})"
    if satavg < MIN_SAT:
        return False, metrics, f"low color content (SATAVG={satavg:.0f})"
    return True, metrics, ""
