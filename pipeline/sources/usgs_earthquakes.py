"""Earthquakes of magnitude 4 and above since 2000 around Azerbaijan, from the USGS earthquake catalogue (ComCat)."""

from __future__ import annotations

import csv
import urllib.parse

from ..core.source import Source, SourceInfo

START, END = "2000-01-01", "2026-12-01"  # a fixed window, so re-runs give the same snapshot
MIN_MAG = 4.0
BBOX = (43.8, 37.6, 51.8, 42.8)  # lon0, lat0, lon1, lat1: the map rectangle
URL = "https://earthquake.usgs.gov/fdsnws/event/1/query?" + urllib.parse.urlencode({
    "format": "csv", "starttime": START, "endtime": END, "minmagnitude": MIN_MAG, "eventtype": "earthquake",
    "minlongitude": BBOX[0], "minlatitude": BBOX[1], "maxlongitude": BBOX[2], "maxlatitude": BBOX[3], "orderby": "time-asc",
})
FILE = "earthquakes.csv"


class UsgsEarthquakes(Source):
    info = SourceInfo(
        id="usgs_earthquakes",
        title="USGS earthquake catalogue (ComCat): magnitude 4+ since 2000",
        publisher="USGS Earthquake Hazards Program",
        homepage="https://earthquake.usgs.gov/earthquakes/search/",
        license="Public domain (USGS)",
        description=f"Every earthquake of magnitude {MIN_MAG:g} or more from {START} to {END} in and around Azerbaijan "
        "(epicentre, magnitude, depth).",
        used_for=["Earthquakes lens"],
    )

    def fetch(self, force=False):
        self.download(URL, FILE, force=force)

    def process(self):
        with open(self.raw_dir / FILE, encoding="utf-8", newline="") as f:
            quakes = [{"time": r["time"][:10], "lon": float(r["longitude"]), "lat": float(r["latitude"]),
                       "mag": float(r["mag"]), "depth_km": float(r["depth"]) if r["depth"] else None} for r in csv.DictReader(f)]
        print(f"    {len(quakes)} earthquakes, M{min(q['mag'] for q in quakes):.1f}–{max(q['mag'] for q in quakes):.1f}")
        return {"vintage": f"USGS ComCat, {START} to {END}, M{MIN_MAG:g}+", "_files": [FILE], "quakes": quakes}
