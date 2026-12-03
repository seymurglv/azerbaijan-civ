from ..core.geo import bbox_intersects, geojson_lines, geojson_rings, load_geojson
from ..core.source import Source, SourceInfo

# Pinned to a release tag so the content (and sha256) cannot change under the same URL.
TAG = "v5.1.2"
BASE = f"https://raw.githubusercontent.com/nvkelso/natural-earth-vector/{TAG}/geojson"
BBOX = (43.5, 37.5, 52.0, 43.0)  # lon/lat window around Azerbaijan and the map margin
CASPIAN = "Caspian Sea"


class NaturalEarth(Source):
    info = SourceInfo(
        id="natural_earth",
        title="Natural Earth 1:10m (countries, lakes, rivers)",
        publisher="Natural Earth",
        homepage="https://www.naturalearthdata.com/",
        license="Public domain",
        description="Neighbouring countries (Russia, Georgia, Armenia, Iran, Türkiye; shown fogged), the Caspian Sea, "
        f"lakes and major rivers. Files are pinned to the natural-earth-vector release {TAG}.",
        used_for=["Neighbouring countries", "Caspian Sea and lakes", "Rivers"],
    )

    FILES = ["ne_10m_admin_0_countries", "ne_10m_lakes", "ne_10m_rivers_lake_centerlines"]

    def _path(self, name):
        return f"{TAG}/{name}.geojson"

    def fetch(self, force=False):
        for name in self.FILES:
            self.download(f"{BASE}/{name}.geojson", self._path(name), force=force)

    def _features(self, name):
        return load_geojson(self.raw_dir / self._path(name))

    def process(self):
        # Every country but Azerbaijan with land in the window, keeping only its rings there.
        # Azerbaijan's own land comes from the rayon outlines (geoboundaries).
        countries = []
        for f in self._features("ne_10m_admin_0_countries"):
            if f["properties"].get("ADM0_A3") == "AZE":
                continue
            rings = [r for r in geojson_rings(f["geometry"]) if bbox_intersects(r, BBOX)]
            if rings:
                countries.append({"name": f["properties"]["ADMIN"], "rings": rings})
        lakes, caspian = [], []
        for f in self._features("ne_10m_lakes"):
            name = f["properties"].get("name")
            rings = [r for r in geojson_rings(f["geometry"]) if bbox_intersects(r, BBOX)]
            if not rings:
                continue
            if name == CASPIAN:
                caspian = rings
            else:
                lakes.append({"name": name, "rings": rings})
        rivers = []
        for f in self._features("ne_10m_rivers_lake_centerlines"):
            p = f["properties"]
            for line in geojson_lines(f["geometry"]):
                if bbox_intersects(line, BBOX):
                    rivers.append(
                        {"name": p.get("name"), "rank": p.get("scalerank", 10), "featurecla": p.get("featurecla"), "line": line}
                    )
        print(f"    {len(countries)} neighbouring countries, {len(lakes)} lakes, Caspian rings {len(caspian)}, {len(rivers)} river lines")
        return {
            "vintage": f"Natural Earth {TAG} (1:10m)",
            "_files": [self._path(n) for n in self.FILES],
            "countries": countries,
            "caspian": caspian,
            "lakes": lakes,
            "rivers": rivers,
        }
