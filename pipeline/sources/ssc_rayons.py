"""Rayon outlines from the State Statistical Committee's own web map (azstat.gov.az/webmap): the 75 units the
committee publishes figures for, as drawn in 2024, each tagged with its economic region ("rayonZona").
"""

from ..core.geo import geojson_rings, load_geojson
from ..core.source import Source, SourceInfo

URL = "https://www.azstat.gov.az/webmap/geojson/inzibati_rayonlar_2024.geojson"
FILE = "inzibati_rayonlar_2024.geojson"


class SscRayons(Source):
    info = SourceInfo(
        id="ssc_rayons",
        title="State Statistical Committee: administrative rayons map (2024)",
        publisher="State Statistical Committee of the Republic of Azerbaijan",
        homepage="https://www.azstat.gov.az/webmap/?lang=en",
        license="Free to use with a reference to the source (stat.gov.az: \"Saytdakı məlumatlardan istifadə edərkən "
        "istinad etmək zəruridir\").",
        description="Official outlines of Azerbaijan's 75 rayons and cities of republican subordination, including "
        "Nakhchivan, Karabakh (with Ağdərə) and East Zangezur, from the layer behind the committee's statistical web map. "
        "Each hex belongs to the rayon most of its 7 sample points fall in.",
        used_for=["Rayon borders", "Economic region membership (checked)", "Azerbaijan's land"],
    )

    def fetch(self, force=False):
        self.download(URL, FILE, force=force)

    def process(self):
        rayons = []
        for f in load_geojson(self.raw_dir / FILE):
            p = f["properties"]
            rayons.append({"name": p["NAME_AZ"], "code": p["rayonCode"], "zone": p["rayonZona"],
                           "area_km2": round(p["Area"], 1), "rings": geojson_rings(f["geometry"])})
        print(f"    {len(rayons)} rayons")
        return {"vintage": "State Statistical Committee web map, administrative rayons 2024", "_files": [FILE], "rayons": rayons}
