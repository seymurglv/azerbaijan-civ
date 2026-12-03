"""Per-Rayon statistics from the State Statistical Committee's open-data API (long-format CSV, one table each).

Each table gives one figure per unit and year; this keeps the latest year of each and maps the committee's English
labels to Rayon ids (regions.SSC_NAMES) and its economic-region rows to region abbreviations (REGION_KEYS). Nakhchivan's units are blank in most economic tables (only the autonomous
republic's total is published): those stay null. Rows for economic regions, the autonomous republic and Bakı's own
city districts are skipped.
"""

from __future__ import annotations

import csv
import re

from ..build.regions import SSC_NAMES
from ..core.source import Source, SourceInfo

API = "https://www.azstat.gov.az/AsisOpenDataApi/csv?table_id={}&lang=en"

# key: (table id, {dimension column: value}, multiplier to the unit, unit)
TABLES = {
    "income": ("DT_BA_362", {}, 1000, "manat"),  # income of the population, thsd. manat
    "agriculture": ("DT_BB_228", {"SUBJECT": "Total"}, 1000, "manat"),  # gross agricultural output, thsd. manat
    "industry": ("DT_BC_019", {}, 1000, "manat"),  # industrial output (works, services), thsd. manat
    "research": ("DT_AD_030", {}, 1000, "manat"),  # gross R&D expenditure, thsd. manat
    "museum_visitors": ("DT_AE_050", {"SUBJECT": "Number of museum visitors, thsd person"}, 1000, "people"),
    "theatre_visitors": ("DT_AE_048", {"SUBJECT": "Number of attendees, thsd person"}, 1000, "people"),
    "physicians": ("DT_AF_045", {"INDICATOR": "Number of physi- cians"}, 1, "people"),  # at 1 January
    "wage": ("DT_AB_080", {}, 1, "manat"),  # average monthly nominal wage
    "unemployment": ("DT_AB_076", {}, 0.01, "share"),  # unemployment rate, per cent → 0..1
    "employed": ("DT_AB_073", {}, 1, "people"),  # employment at the end of the year
}

# Label spellings that differ from table 1.15's (normalised: see _norm).
ALIASES = {"khankandi city": "xankendi", "agdash district": "agdas", "khojavand district": "xocavend"}
# Bakı's own 12 city districts (its Inner Rayons), listed under "Baku city - total" in some tables.
BAKU_DISTRICTS = {f"{n} district" for n in ("binagadi", "garadagh", "khatai", "khazar", "narimanov", "nasimi", "nəsimi", "nizami",
                                             "pirallahi", "sabail", "sabunchu", "surakhani", "surakhany", "yasamal")}

# Known errors in the API: (key, rayon id or region abbreviation, year) → value in table units.
CORRECTIONS = {
    # API gives 10.8; the committee's spreadsheet 3_13.6en.xls (museums by region, 2025) gives 108 thousand visitors.
    ("museum_visitors", "gence", "2025"): 108.0,
    # API gives 15.3 for Lənkəran-Astara; its six rayons in the same table add up to 153.0 thousand.
    ("museum_visitors", "LA", "2025"): 153.0,
}


def _norm(label: str) -> str:
    s = re.sub(r"\s+", " ", label).strip().lower().replace("\u0441", "c")  # one table spells "economic" with a Cyrillic с
    return re.sub(r"\s*-\s*total$", "", s)


# Economic-region rows (spelled several ways across tables) → regions.REGIONS abbreviation; first match wins.
REGION_KEYS = [("daghlig shirvan", "DS"), ("shirvan-salyan", "SS"), ("absheron", "AX"), ("central aran", "MA"),
               ("zang", "EZ"), ("ganja", "GD"), ("garabagh", "QR"), ("karabakh", "QR"), ("gazakh", "QT"), ("guba", "QX"),
               ("lankaran", "LA"), ("mil-mughan", "MM"), ("nakhchivan", "NX"), ("shaki", "SZ"), ("sheki", "SZ")]


def _region(label: str) -> str | None:
    if not any(w in label for w in ("region", "republic", "repubublic")):
        return None
    return next((abbr for key, abbr in REGION_KEYS if key in label), None)


LOOKUP = {_norm(k): v for k, v in SSC_NAMES.items()} | ALIASES
NATIONAL = {"republic of azerbaijan", "azerbaijan republic"}


def _skip(label: str) -> bool:
    """Region, republic and Bakı city-district rows (not Rayons)."""
    return label in BAKU_DISTRICTS or "other" in label


class SscStats(Source):
    info = SourceInfo(
        id="ssc_stats",
        title="State Statistical Committee: regional statistics (open-data API)",
        publisher="State Statistical Committee of the Republic of Azerbaijan",
        homepage="https://www.stat.gov.az/source/regions/",
        license="Free to use with a reference to the source (stat.gov.az).",
        description="Per-rayon tables, latest year of each: population income (DT_BA_362), gross agricultural output "
        "(DT_BB_228), industrial output (DT_BC_019), R&D expenditure (DT_AD_030), museum (DT_AE_050) and theatre "
        "(DT_AE_048) visitors, physicians (DT_AF_045), average monthly wage (DT_AB_080), unemployment rate (DT_AB_076) "
        "and employment (DT_AB_073). Nakhchivan's rayons are blank in the economic tables.",
        used_for=["Yields (Gold, Food, Production, Science, Culture)", "Wage, unemployment, income and doctor lenses"],
    )

    def fetch(self, force=False):
        for table, *_ in TABLES.values():
            self.download(API.format(table), f"{table}.csv", force=force)

    def process(self):
        out, unknown = {}, set()
        for key, (table, dims, mult, unit) in TABLES.items():
            with open(self.raw_dir / f"{table}.csv", encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))
            regcol = next(c for c in rows[0] if "REGION" in c)
            rows = [r for r in rows if all(re.sub(r"\s+", " ", r[c]).strip() == v for c, v in dims.items())]
            year = max(r["TIME_PERIOD"] for r in rows)
            values, regions, national = {}, {}, None
            for r in rows:
                if r["TIME_PERIOD"] != year:
                    continue
                label = _norm(r[regcol])
                v = None if r["OBS_VALUE"] in ("", "Null", "-") else float(r["OBS_VALUE"])
                if label in NATIONAL:
                    national = v
                    continue
                if (abbr := _region(label)) is not None:
                    v = CORRECTIONS.get((key, abbr, year), v)
                    regions[abbr] = None if v is None else round(v * mult, 4)
                    continue
                rid = LOOKUP.get(label)
                if rid is None:
                    if not _skip(label):
                        unknown.add(f"{table}: {r[regcol]!r}")
                    continue
                v = CORRECTIONS.get((key, rid, year), v)
                values[rid] = None if v is None else round(v * mult, 4)
                if rid == "baki":
                    regions["BA"] = values[rid]  # Bakı is a City and an economic region
            if national is None and unit != "share":  # no national row (industry): Bakı + the 13 other regions
                national = sum(v for v in regions.values() if v is not None) / mult
            out[key] = {"table": table, "title": re.sub(r"\s+", " ", rows[0]["DATASET_TITLE"]).strip(), "year": int(year),
                        "unit": unit, "values": values, "regions": regions,
                        "national": None if national is None else round(national * mult, 4)}
            have = sum(v is not None for v in values.values())
            print(f"    {key:17} {table} {year}: {have}/75 units, regions {sorted(regions)}")
        if unknown:
            raise ValueError(f"unmatched unit labels: {sorted(unknown)}")
        return {"vintage": "State Statistical Committee open data, latest year of each table",
                "_files": [f"{t}.csv" for t, *_ in TABLES.values()], "tables": out}
