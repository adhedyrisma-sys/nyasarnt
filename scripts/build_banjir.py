"""Data banjir untuk mode Banjir di peta (sumber: Jakarta Satu, Dinas SDA DKI Jakarta).

- Genangan berulang (titik yang pernah tergenang, 2022-2024), digabung per lokasi
- Pompa air
- Pos pengamatan tinggi muka air (lokasi + batas Waspada/Siaga/Bahaya)

Unduh dulu ke raw/banjir/ (lihat README), lalu: python3 scripts/build_banjir.py
"""
import json, math, os, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = lambda *p: os.path.join(ROOT, *p)
feats = lambda n: json.load(open(R("raw/banjir", n)))["features"]

def cm(v):
    try:
        return round(float(str(v).replace(",", ".").split("-")[-1]))
    except ValueError:
        return None

def d(a, b):
    return math.hypot((a[0] - b[0]) * 110540 * math.cos(math.radians(6.2)), (a[1] - b[1]) * 110540)

spots = []
for f in feats("genangan.json"):
    a, g = f["attributes"], f.get("geometry") or {}
    if not all(isinstance(g.get(k), (int, float)) for k in ("x", "y")):
        continue  # koordinat rusak/kosong di data sumber
    p = (round(g["x"], 5), round(g["y"], 5))
    h = cm(a["TINGGI_GEN"])
    day = datetime.datetime.utcfromtimestamp(a["TGL_AWAL"] / 1000).strftime("%Y-%m-%d") if a["TGL_AWAL"] else None
    near = next((s for s in spots if d(s["p"], p) < 60), None)
    if near:
        near["n"] += 1
        near["h"] = max(near["h"] or 0, h or 0) or None
        if day and (not near["last"] or day > near["last"]):
            near["last"], near["sebab"] = day, (a["PENYEBAB_GEN"] or "").strip()
        continue
    spots.append({"p": p, "lokasi": (a["LOKASI"] or "").strip(), "kota": (a["WADMKK"] or "").title(),
                  "h": h, "n": 1, "last": day, "sebab": (a["PENYEBAB_GEN"] or "").strip()})

pompa = [{"p": (round(f["geometry"]["x"], 5), round(f["geometry"]["y"], 5)), "nama": f["attributes"]["LOKPOMPA"],
          "unit": f["attributes"]["JMLPOMPA"], "alamat": f["attributes"]["ALAMAT"]}
         for f in feats("pompa.json") if isinstance((f.get("geometry") or {}).get("x"), (int, float))]
tma = [{"p": (round(f["attributes"]["LONG_"], 5), round(f["attributes"]["LAT"], 5)), "nama": f["attributes"]["ALAMAT"],
        "waspada": f["attributes"]["WASPADA"], "siaga": f["attributes"]["SIAGA"], "bahaya": f["attributes"]["BAHAYA"]}
       for f in feats("tma.json") if isinstance(f["attributes"]["LAT"], (int, float))]

json.dump({"source": "Jakarta Satu · Dinas Sumber Daya Air DKI Jakarta", "genangan": spots, "pompa": pompa, "tma": tma},
          open(R("public/data/banjir.json"), "w"), ensure_ascii=False, separators=(",", ":"))
print(len(spots), "lokasi genangan,", len(pompa), "pompa,", len(tma), "pos TMA")
