# Azerbaijan Civ

A strategy-game-style hex map of the real Azerbaijan, built from public data: terrain, the 75 rayons and cities, yields (Gold, Food, Production, Science, Culture) and lenses, each shown next to its real figure.

**Live:** https://seymurglv.github.io/azerbaijan-civ/

Based on Andrej Karpathy's USA Civ ([post](https://x.com/karpathy/status/2125779541952246039), [site](https://karpathy.ai/usaciv/)). The frontend and hex-grid code are his (MIT, notice kept in [LICENSE](LICENSE)); the data pipeline is new.

## Run it

```bash
uv run python -m pipeline all     # fetch, process and build the data into web/data, then check it
uv run python -m pipeline serve   # http://127.0.0.1:8765
```

The site is the static `web/` folder. Pushing to `main` publishes it to GitHub Pages.

## Data

| Source | Used for | Licence |
|---|---|---|
| State Statistical Committee of the Republic of Azerbaijan: rayon map (2024), table 1.15, open-data API | Rayon outlines, area and population, yields and most lenses | Free to reuse with a reference to stat.gov.az |
| ESA WorldCover 2021 | Land cover, forest, farmland, built-up | CC BY 4.0 |
| Tilezen terrain tiles (AWS Open Data) | Elevation | Mixed open sources, attribution required |
| USGS ComCat | Earthquakes, M4+ since 2000 | Public domain |
| Natural Earth | Neighbours, Caspian, rivers | Public domain |
| OpenStreetMap | City banner positions | ODbL 1.0 |

Karabakh and East Zangezur figures count registered residents, many of them still displaced. Design decisions are in [docs/design.md](docs/design.md); file formats in [docs/DATA_CONTRACTS.md](docs/DATA_CONTRACTS.md).
