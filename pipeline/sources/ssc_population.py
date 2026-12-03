"""Area and population of every Rayon (State Statistical Committee table 1.15, English edition)."""

from __future__ import annotations

import xlrd

from ..core.source import Source, SourceInfo

URL = "https://www.stat.gov.az/source/demoqraphy/en/001_15en.xls"
FILE = "001_15en.xls"


def _num(v):
    return float(v) if isinstance(v, (int, float)) else None


class SscPopulation(Source):
    info = SourceInfo(
        id="ssc_population",
        title="Area, population and density by economic region and rayon (table 1.15)",
        publisher="State Statistical Committee of the Republic of Azerbaijan",
        homepage="https://www.stat.gov.az/source/demoqraphy/?lang=en",
        license="Official statistics, free to reuse with attribution to the State Statistical Committee",
        description="Territory (thousand km², including Caspian islands) and population (thousands) of every rayon "
        "and city, at the 2019 census and on 1 January 2026. Figures for Karabakh and East Zangezur count people "
        "registered there, many of them still displaced, not only current residents. Bakı's 12 inner rayons are "
        "listed separately.",
        used_for=["Population of each City", "Bakı's inner rayons"],
    )

    def fetch(self, force=False):
        self.download(URL, FILE, force=force, expect_binary=True)

    def process(self):
        sh = xlrd.open_workbook(self.raw_dir / FILE).sheet_by_index(0)
        units, inner, region = [], [], None
        for r in range(4, sh.nrows):
            label = str(sh.cell_value(r, 1)).strip()
            if not label or label == "including:" or label[0].isdigit():
                continue
            row = {"label": label, "area_thsd_km2": _num(sh.cell_value(r, 2)),
                   "pop_2019_thsd": _num(sh.cell_value(r, 3)), "pop_2026_thsd": _num(sh.cell_value(r, 4))}
            if label == "Republic of Azerbaijan":
                total = row
            elif label == "Baku city - total":
                region = "Baku"
                units.append({**row, "region_label": label})
            elif label.endswith("economic region - total"):
                region = label
            elif region == "Baku":
                inner.append(row)
            else:
                units.append({**row, "region_label": region})
        print(f"    {len(units)} rayons and cities, {len(inner)} Bakı inner rayons")
        return {"vintage": "SSC, population on 1 January 2026", "_files": [FILE], "total": total, "units": units, "baku_inner": inner}
