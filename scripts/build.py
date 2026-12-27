#!/usr/bin/env python3
"""The planets, the Moon and Pluto, from NASA's Planetary Fact Sheet, with moon counts from JPL. Standard library only.

python3 scripts/build.py                     fetch both pages, build data/planets.csv
python3 scripts/build.py SHEET.html JPL.html  use downloaded copies
"""
import csv, html, re, sys, time, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
SHEET = "https://nssdc.gsfc.nasa.gov/planetary/factsheet/"
JPL = "https://ssd.jpl.nasa.gov/sats/discovery.html"
BODIES = "Mercury Venus Earth Moon Mars Jupiter Saturn Uranus Neptune Pluto".split()

def fetch(url):
    for i in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "DataHub (+https://datahub.io)"}), timeout=120) as r: return r.read()
        except OSError:
            if i == 4: raise
            time.sleep(15 * (i + 1))
given = sys.argv[1:]
sheet, jpl = [b.decode("utf-8", "replace") for b in ([Path(p).read_bytes() for p in given] if len(given) == 2 else [fetch(SHEET), fetch(JPL)])]
strip = lambda s: " ".join(html.unescape(re.sub(r"<[^>]*>", "", s)).split())

rows = [[strip(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S | re.I)] for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", sheet, re.S | re.I)]
rows = [r for r in rows if len(r) == 11]
assert [c.capitalize() for c in rows[0][1:]] == BODIES, rows[0]
T = {r[0]: r[1:] for r in rows if r[0]}
def nums(label):
    assert label in T, (label, list(T))
    out = []
    for c in T[label]:
        c = c.replace(",", "").rstrip("*")
        assert c == "Unknown" or re.fullmatch(r"-?\d+(\.\d+)?", c), (label, c)
        out.append("" if c == "Unknown" else c)
    return out
def yes(label):
    assert set(T[label]) <= {"Yes", "No", "Unknown"}, T[label]
    return [{"Yes": "yes", "No": "no", "Unknown": ""}[c] for c in T[label]]

moons = {p: int(n) for p, n in re.findall(r"Satellites of\s+(?:Dwarf Planet\s+)?(\w+):\s*(\d+)", re.sub(r"<[^>]*>", " ", jpl))}
assert set(moons) == {"Mars", "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto"} and moons["Saturn"] >= 274 and moons["Jupiter"] >= 95, moons
moons.update(Mercury=0, Venus=0, Earth=1, Moon=0)  # JPL's list leaves out Earth's Moon and the bodies without any

C = {k: nums(v) for k, v in {"mass": "Mass (1024kg)", "diam": "Diameter (km)", "dens": "Density (kg/m3)", "grav": "Gravity (m/s2)", "esc": "Escape Velocity (km/s)", "rot": "Rotation Period (hours)", "day": "Length of Day (hours)", "dist": "Distance from Sun (106 km)", "peri": "Perihelion (106 km)", "aph": "Aphelion (106 km)", "year": "Orbital Period (days)", "vel": "Orbital Velocity (km/s)", "inc": "Orbital Inclination (degrees)", "ecc": "Orbital Eccentricity", "tilt": "Obliquity to Orbit (degrees)", "temp": "Mean Temperature (C)", "press": "Surface Pressure (bars)"}.items()}
ring, mag = yes("Ring System?"), yes("Global Magnetic Field?")
out = []
for i, b in enumerate(BODIES):
    g = {k: v[i] for k, v in C.items()}
    out.append({"name": b, "kind": {"Moon": "moon", "Pluto": "dwarf planet"}.get(b, "planet"), "goes_round": "Earth" if b == "Moon" else "Sun",
        "diameter_km": g["diam"], "mass_10_24_kg": g["mass"], "density_kg_m3": g["dens"], "gravity_m_s2": g["grav"], "escape_velocity_km_s": g["esc"],
        "distance_million_km": g["dist"], "nearest_million_km": g["peri"], "farthest_million_km": g["aph"],
        "year_earth_days": g["year"], "day_hours": g["day"], "day_earth_days": f"{float(g['day']) / 24:.2f}", "spin_hours": g["rot"].lstrip("-"), "spins_backwards": "yes" if g["rot"][0] == "-" else "no",
        "axis_tilt_degrees": g["tilt"], "orbit_speed_km_s": g["vel"], "orbit_tilt_degrees": g["inc"], "orbit_eccentricity": g["ecc"],
        "mean_temperature_c": g["temp"], "surface_pressure_bar": g["press"], "moons": moons[b], "rings": ring[i], "magnetic_field": mag[i]})
e = out[2]; assert e["gravity_m_s2"] == "9.8" and e["day_hours"] == "24.0" and 12700 < float(e["diameter_km"]) < 12800, e
with open(ROOT / "data" / "planets.csv", "w", newline="", encoding="utf-8") as h:
    w = csv.DictWriter(h, list(out[0]), lineterminator="\n"); w.writeheader(); w.writerows(out)
print("planets.csv", len(out))
