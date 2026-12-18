#!/usr/bin/env python3
"""Install numpy + scikit-learn (+ mandatory deps) WITHOUT pip.
Python 3.11 on x86_64: the newest releases of numpy/scipy/sklearn dropped
cp311 wheels, so we pin the newest cp311-compatible versions, fetch their
version-specific PyPI metadata, unpack into ~/pylibs, verify imports.
Approved scope only: numpy, scipy, joblib, threadpoolctl, scikit-learn."""
import json, os, sys, urllib.request, zipfile

PYLIBS = os.path.expanduser("~/pylibs")
UA = {"User-Agent": "negaar-carpet-dataset/2.0 (local experiment bootstrap)"}
PINNED = {
    "numpy": ["2.2.6", "2.2.4", "2.1.3"],
    "scipy": ["1.15.3", "1.15.2", "1.14.1"],
    "scikit-learn": ["1.7.2", "1.7.1", "1.6.1"],
    "joblib": ["1.5.2", "1.5.1", "1.4.2"],
    "threadpoolctl": ["3.6.0", "3.5.0"],
}


def pick_wheel(pkg, version):
    url = (f"https://pypi.org/pypi/{pkg}/{version}/json" if version
           else f"https://pypi.org/pypi/{pkg}/json")
    data = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))
    if version:
        files = data["urls"]
    else:
        ver = data["info"]["version"]
        files = data["releases"][ver]
    cands = []
    for f in files:
        fn = f["filename"]
        if not fn.endswith(".whl") or f["packagetype"] != "bdist_wheel":
            continue
        if any(bad in fn for bad in ("musl", "aarch64", "i686", "win", "macos", "s390", "ppc")):
            continue
        ok_cp = ("cp311" in fn) or ("none-any" in fn) or ("abi3" in fn)
        ok_plat = any(p in fn for p in ("manylinux", "linux_x86_64")) or ("none-any" in fn)
        if ok_cp and ok_plat:
            cands.append((f["url"], fn))
    if not cands:
        return None
    cands.sort(key=lambda x: x[1])
    return cands[-1]


for pkg, versions in PINNED.items():
    chosen = None
    for v in versions:
        chosen = pick_wheel(pkg, v)
        if chosen:
            url, fn = chosen
            print(f"{pkg}=={v}: {fn}")
            break
    if not chosen:
        raise SystemExit(f"FAIL: no cp311 wheel found for {pkg} in {versions}")
    dest = os.path.join("/tmp", fn)
    if not os.path.exists(dest):
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=600) as r:
            blob = r.read()
        with open(dest, "wb") as fh:
            fh.write(blob)
    with zipfile.ZipFile(dest) as z:
        z.extractall(PYLIBS)
    print(f"  unpacked -> {PYLIBS}")

os.environ["PYTHONPATH"] = PYLIBS
code = ("import numpy, scipy, sklearn, joblib, threadpoolctl as t; "
        "print('numpy', numpy.__version__); print('scipy', scipy.__version__); "
        "print('sklearn', sklearn.__version__); print('joblib', joblib.__version__); "
        "print('threadpoolctl', t.__version__)")
import subprocess
r = subprocess.run([sys.executable, "-c", code], env=os.environ, capture_output=True, text=True)
print(r.stdout or r.stderr)
assert r.returncode == 0, "import verification failed"
print("OK — installed scope: numpy, scipy (sklearn dep), joblib, threadpoolctl, scikit-learn.")
