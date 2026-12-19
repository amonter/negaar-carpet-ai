#!/usr/bin/env python3
"""PNG pixel checks for D2: colorway reflected in exported map + before/after sheet."""
import os, struct, sys, zlib
sys.path.insert(0, os.path.expanduser('~/pylibs'))
sys.path.insert(0, os.path.expanduser('~/negaar-carpet-ai/ml/tools'))
from png import write_png


def read_png_pixels(path):
    data = open(path, 'rb').read()
    assert data[:8] == b'\x89PNG\r\n\x1a\n'
    pos = 8
    idat = b''
    W = H = None
    ctype = None
    while pos < len(data):
        ln = struct.unpack('>I', data[pos:pos + 4])[0]
        tag = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + ln]
        if tag == b'IHDR':
            W, H, depth, ctype = struct.unpack('>IIBB', chunk[:10])
        elif tag == b'IDAT':
            idat += chunk
        pos += 12 + ln
    raw = zlib.decompress(idat)
    ch = 3 if ctype == 2 else 4
    stride = W * ch
    px = bytearray(W * H * ch)
    prev = bytearray(stride)
    p = 0
    for y in range(H):
        ft = raw[p]
        p += 1
        row = bytearray(raw[p:p + stride])
        p += stride
        if ft == 1:
            for i in range(ch, stride):
                row[i] = (row[i] + row[i - ch]) % 256
        elif ft == 2:
            for i in range(stride):
                row[i] = (row[i] + prev[i]) % 256
        elif ft == 3:
            for i in range(stride):
                a = row[i - ch] if i >= ch else 0
                row[i] = (row[i] + ((a + prev[i]) // 2)) % 256
        elif ft == 4:
            for i in range(stride):
                a = row[i - ch] if i >= ch else 0
                b = prev[i]
                c = prev[i - ch] if i >= ch else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                row[i] = (row[i] + pr) % 256
        px[y * stride:(y + 1) * stride] = row
        prev = row
    return W, H, ch, px


# 1) the PNG exported during d2_test (background was #00ff44 at download time)
W, H, ch, px = read_png_pixels('/tmp/e2e/desktop_png_negaar-map-176x176.png')
target = (0, 255, 68)
hits = sum(1 for i in range(0, len(px), ch)
           if (px[i], px[i + 1], px[i + 2]) == target)
pct = hits / (W * H) * 100
print(f'exported PNG: {W}x{H}, exact #00ff44 pixels: {hits} ({pct:.1f}%)')
print('COLORWAY REFLECTED IN PNG EXPORT:', hits > 500)

# 2) before/after sheet from the two screenshots
W1, H1, ch1, px1 = read_png_pixels('/tmp/e2e/d2_before.png')
W2, H2, ch2, px2 = read_png_pixels('/tmp/e2e/d2_after.png')
assert (W1, H1) == (W2, H2), 'screenshot sizes differ'
PAD = 24
SW = W1 * 2 + PAD * 3
SH = H1 + PAD * 2
sheet = [[(245, 242, 235)] * SW for _ in range(SH)]

def blit(pxb, chn, ox):
    for y in range(H1):
        row = sheet[y + PAD]
        for x in range(W1):
            i = (y * W1 + x) * chn
            row[ox + x] = (pxb[i], pxb[i + 1], pxb[i + 2])

blit(px1, ch1, PAD)
blit(px2, ch2, W1 + PAD * 2)
p = os.path.expanduser('~/negaar-carpet-ai/ml/experiments/d2_before_after.png')
write_png(p, SW, SH, [b"".join(bytes(c) for c in row) for row in sheet])
print(p, os.path.getsize(p), 'bytes')
