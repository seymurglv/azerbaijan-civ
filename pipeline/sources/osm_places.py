"""Cities and towns of Azerbaijan from OpenStreetMap (Overpass API): positions for the City banners."""

from __future__ import annotations

import json
import urllib.parse

from ..core.source import Source, SourceInfo

QUERY = ('[out:json][timeout:60];area["ISO3166-1"="AZ"][admin_level=2]->.a;'
         'node(area.a)["place"~"^(city|town)$"];out body;')
URL = "https://overpass-api.de/api/interpreter?data=" + urllib.parse.quote(QUERY)
FILE = "places.json"


class OsmPlaces(Source):
    info = SourceInfo(
        id="osm_places",
        title="OpenStreetMap: cities and towns of Azerbaijan",
        publisher="OpenStreetMap contributors (via the Overpass API)",
        homepage="https://www.openstreetmap.org/",
        license="ODbL 1.0. © OpenStreetMap contributors",
        description="Every node tagged place=city or place=town in Azerbaijan. Used only for where each City's "
        "banner sits (its rayon's administrative centre), never for statistics.",
        used_for=["City banner positions"],
    )

    def fetch(self, force=False):
        self.download(URL, FILE, force=force)

    def process(self):
        els = json.loads((self.raw_dir / FILE).read_text())["elements"]
        places = [{"name": e["tags"].get("name:az") or e["tags"].get("name"), "name_en": e["tags"].get("name:en"),
                   "place": e["tags"].get("place"), "lon": e["lon"], "lat": e["lat"]} for e in els]
        print(f"    {len(places)} places")
        return {"vintage": "OpenStreetMap", "_files": [FILE], "places": places}
