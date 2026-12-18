#!/usr/bin/env python3
"""Find real Commons category names for carpet classes via allcategories prefix probe.
Avoids the (currently overloaded) search endpoint entirely."""
import json, time, urllib.request, urllib.parse

API = "https://commons.wikimedia.org/w/api.php"

def api(params, tries=4):
    url = API + "?" + urllib.parse.urlencode(params)
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "negaar-dataset/1.0 (contact: challenge cohort)"}), timeout=30) as r:
                return json.loads(r.read().decode())
        except Exception as e:
            print("  retry", i + 1, str(e)[:70]); time.sleep(2 * (i + 1))
    return None

PREFIXES = ["Turkmen", "Turcoman", "Baluch", "Bokhara", "Bukhara",
            "Carpets of Afghanistan", "Afghan", "Herat", "Khal Mohammadi",
            "Tekke", "Yomut", "Ersari", "Saryk", "Salor", "Filpai", "Boteh"]
found = {}
for p in PREFIXES:
    d = api({"action": "query", "format": "json", "list": "allcategories",
             "acprefix": p, "aclimit": 30, "acprop": "size"})
    if not d:
        continue
    cats = [(c["*"], c.get("size", 0)) for c in d["query"]["allcategories"]]
    # keep only plausible pattern-related cats
    keep = [(n, s) for (n, s) in cats
            if any(w in n.lower() for w in ["carpet", "rug", "weaving", "textile", "pile"])]
    found[p] = keep
    print(f"[{p}]", len(cats), "cats;", len(keep), "relevant:")
    for n, s in keep[:10]:
        print(f"    {n}  ({s} pages)")

json.dump(found, open("/tmp/commons_cats.json", "w"), indent=1)
print("\nsaved -> /tmp/commons_cats.json")
