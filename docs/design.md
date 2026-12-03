# Azerbaijan Civ — Design

An explorable, strategy-game-style map of Azerbaijan built from real public data, inspired by Andrej Karpathy's "USA Civ" ([tweet](https://x.com/karpathy/status/2125779541952246039), [site](https://karpathy.ai/usaciv/)). Vocabulary lives in [GLOSSARY.md](../GLOSSARY.md).

## Settled decisions

| # | Topic | Decision |
|---|-------|----------|
| Q1 | Goal and audience | An Azerbaijan counterpart of Karpathy's USA Civ, shared publicly as a quote tweet of his post. It's a fun thing to browse, for anyone curious about Azerbaijan, and the numbers must be accurate enough that it also works as a serious statistics atlas. |
| Q2 | Framing | Keep the strategy-game language (Gold, Production, Wonders…) for presentation, but always show the **Real Figure** next to every **Yield**, e.g. "🪙 Gold 42 — GDP ₼3.1bn". |
| Q3 | Territory | Cover all of Azerbaijan within its internationally recognized borders: the mainland, the Nakhchivan exclave, and Karabakh / East Zangezur. Missing official figures are shown as visible **Data Gaps**, never left out silently. |
| Q4 | Language | English interface with Azerbaijani spellings of place names (Bakı, Gəncə, Şəki). All interface text sits in one string table so an Azerbaijani toggle can be added later. |
| Q5 | Data freshness | A **Snapshot** of the latest available year, produced by a pipeline that can be re-run. No automatic updates (official statistics come out yearly). |
| Q6 | Map unit | A hex grid of roughly 6 km (~2,800 **Hexes**) carries **Terrain** and features. Statistics are reported per **Rayon** (~77 units), because that is the level official data is published at. |
| Q7 | Cities | Each **Rayon** is one **City**. Its **Borders** are the Rayon's official boundary. Bakı is the **Capital**. |
| Q8 | Version 1 scope | Hex map with Terrain, **Lenses**, **City View**, **Explorer** (table + scatter plot linked to the map) and **Wonders** (a short, hand-checked list: Old City of Baku, Gobustan, Sheki, Hyrcanian Forests, Khinalug). A trailer follows once the site is done (see Q20). Advisors come in version 2. |
| Q9 | Build and hosting | A static site with no server: a Python pipeline prepares the data files and a plain web page draws the map. Published on GitHub Pages (github.io) from a public GitHub repo, so the code can be seen too. |
| Q10 | Visual style | Our own flat, stylized hexes, colored from real land cover and elevation, with our own simple icons. Genre-inspired, without Civilization's art, fonts or interface. |
| Q11 | Devices | Desktop first. It must stay usable on a phone (view and pan the map), but the Explorer is designed for large screens. |
| Q12 | Name | Working title "Azerbaijan Civ". Easy to rename later. |
| Q13 | "District" | The administrative unit is called a **Rayon**. "District" is kept free for the game meaning (a City's industry specialty). |
| Q14 | Bakı | Bakı is one City. Its 12 **Inner Rayons** appear inside its City View where data exists. Lenses offer per-person versions so Bakı doesn't swamp every map. |
| Q15 | Nakhchivan | Nakhchivan's rayons and Naxçıvan city are ordinary Rayons and Cities, with no separate autonomous-republic level. The map marks it as an exclave. |
| Q16 | Grid decision record | Recorded in [ADR 0001](adr/0001-hexes-for-the-map-rayons-for-the-statistics.md). |
| Q17 | Code reuse | Copy Karpathy's MIT-licensed frontend and hex grid code (keeping his copyright notice) and write a new Python pipeline for Azerbaijan that outputs the same JSON file layout. His terrain art is his own drawing code, re-tuned for Azerbaijan's landscapes. Source: the `usaciv-source.zip` linked from the site's "?" button. |
| Q18 | Hex values | A Rayon statistic colors every Hex in that Rayon the same. Figures are not spread across Hexes by population. See [ADR 0001](adr/0001-hexes-for-the-map-rayons-for-the-statistics.md). |
| Q19 | Pace | Ship version 1 within days, while Karpathy's post is still being shared. Keep the Q8 features but use only the ~10 easiest data sources, and add more after launch. |
| Q20 | Trailer | A short trailer for the quote tweet, made with HyperFrames after the site is finished and reviewed. The user posts the tweet; Claude drafts its text. |
| Q21 | Repo and credit | Public repo `seymurglv/azerbaijan-civ`, site at `seymurglv.github.io/azerbaijan-civ`. Karpathy's MIT notice is kept, and the README and the site's "?" panel show a visible "Based on Andrej Karpathy's USA Civ" credit linking to his post. |
| Q27 | Interface palette | Azerbaijani carpet colours (Qarabağ and Quba weaves) for everything around the map: indigo panels, madder-red frames and pressed states, saffron accents, ivory text, turquoise for the selected row. The top bar carries a carpet border band, and the brand mark is a buta. Terrain art and data colours (yields, lens ramps) are unchanged. No US wording or US data anywhere on the site; the only "USA" left is the credit to Karpathy's USA Civ (Q21). |

## Data decisions

| # | Topic | Decision |
|---|-------|----------|
| Q22 | Yields | Azerbaijan publishes no GDP and no jobs by sector per rayon, so the yields are output-based. 💰 Gold = population income (₼). 🌾 Food = agricultural output (₼). ⚙️ Production = industrial output (₼). 🔬 Science = research spending. 🎭 Culture = museum and theatre visitors. All come from the State Statistical Committee, and the Almanac says wherever a table falls short. |
| Q23 | Version 1 lenses | Population density, growth since 2019, average wage, unemployment, income per person, doctors per 10,000 people, forest, farmland, built-up, earthquakes (USGS, magnitude 4+ since 2000). |
| Q24 | Karabakh and East Zangezur | Show the official figures with a visible note: "registered population; many residents still displaced". |
| Q25 | Ağdərə | Take its outline from OpenStreetMap and cut it out of Tərtər, Kəlbəcər and Xocalı, so all 75 units appear on the map. |
| Q26 | Resources | Power plants, oil and gas fields, airports and ports come after launch. Version 1 has only the five UNESCO sites as Wonders. |

## Build notes (first map, 2026-12-03)

- **Rayons follow the State Statistical Committee's 75 units**: Lənkəran, Şəki and Yevlax are each one unit (city and rayon together), and Şuşa city sits inside Şuşa rayon. Their outlines come from the committee's own web map (`inzibati_rayonlar_2024.geojson`, behind azstat.gov.az/webmap), which also gives each unit's economic region; the build fails if REGIONS disagrees with it.
- **Why not geoBoundaries**: its Azerbaijan outlines are traced from Wikipedia (2020). Against the committee's official areas, 19 units were off by more than 15%: city territories were drawn as urban cores only (Naxçıvan 30 km² vs 192), the Babək/Kəngərli line predated 2004, and Ağdərə was missing. With the committee's outlines every rayon's hex area is within 15% of its official area, except the five smallest cities (one to four 32 km² hexes) and Samux (part of it is the Mingəçevir Reservoir, drawn as water).
- **The committee's two area figures differ** for a few units: its map vs table 1.15, e.g. Lənkəran 1,144 vs 1,540 km², Salyan 1,844 vs 1,600. The map draws the borders; the Almanac quotes table 1.15.
- **Map units are scaled** (×7.14 per km) so a 3.5 km hex is 25 units, the size Karpathy's art was drawn for.
- **Sources so far**: State Statistical Committee web map (rayon outlines), AWS Terrain Tiles (elevation; NOAA's ERDDAP server was unreachable), ESA WorldCover 2021 (land cover, lakes), Natural Earth (neighbours, Caspian, rivers), OpenStreetMap (banner positions only), State Statistical Committee table 1.15 (population on 1 January 2026).
- **One dependency** (`xlrd`) reads the Committee's .xls files; Karpathy's pipeline is standard-library only.

## Build notes (yields and lenses, 2026-12-03)

- **Tables** (State Statistical Committee open-data API, latest year, source `ssc_stats`): Gold = income of the population (DT_BA_362), Food = gross agricultural output (DT_BB_228), Production = industrial output (DT_BC_019, not DT_BC_023, which is shipped goods), Science = R&D spending (DT_AD_030), Culture = museum visitors (DT_AE_050) + professional-theatre attendance (DT_AE_048); lenses also use wages (DT_AB_080), unemployment (DT_AB_076), physicians (DT_AF_045) and employment (DT_AB_073).
- **Coverage (2025)**: Nakhchivan's 8 rayons are blank in the income, industry, wage, unemployment and employment tables (only the autonomous republic's total is published); Xankəndi, Ağdərə and Xocavənd have gaps in some tables. These show as Data Gaps.
- **Zeros, not gaps**: the R&D and theatre tables list only rayons (and regions) that have research organisations or theatres; the rest count as 0, and the Yield descriptions say so. A listed but blank figure stays null.
- **Regions** use the committee's own economic-region rows, so Nakhchivan has region figures even where its rayons do not.
- **Two API errors corrected** (in `ssc_stats.CORRECTIONS`): Gəncə's 2025 museum visitors (API 10.8 thousand; the committee's spreadsheet 3_13.6en.xls says 108) and the Lənkəran-Astara museum total (API 15.3 thousand; its six rayons add up to 153.0). Every other region total matches the sum of its rayons.
- **Per-person lenses** in Karabakh and East Zangezur divide by the registered population, most of whom still live elsewhere, so income and doctors per person look far lower there; their legends carry the Q24 note.
- **Earthquakes** are USGS ComCat M4+ epicentres from 2000-01-01 to 2026-12-01 within 25 km of each hex (579 in the map rectangle).
- **Money** is drawn in manat (₼). The frontend's money format keeps Karpathy's key `usd`.

## Build notes (Azerbaijani interface, 2026-12-03)

- **City View** shows only what the committee publishes per rayon: an overview (area, density, the five yields with their rank among the Cities that have a figure, and living standards against Azerbaijan as a whole), the land-cover mix of the City's own hexes with nearby earthquakes, and its five peers closest in population. The US sections (citizens, industry districts, GDP by industry, member counties, resource sites) are gone.
- **Explorer** is the only dashboard (Q8): economic regions or Cities, a table and a scatter plot linked to the map. The other advisors wait for version 2.
- **`pipeline check`** now enforces Azerbaijan's rules (rayon slugs, 14 regions, density against the committee's population) instead of the US ones.

## Open questions

- Bakı's Inner Rayons in its City View (the committee publishes R&D, museums, theatres and physicians for them).
