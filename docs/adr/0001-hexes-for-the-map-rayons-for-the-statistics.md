# Hexes for the map, Rayons for the statistics

The map is a grid of ~6 km hexes, but every official statistic belongs to one of ~77 Rayons, because that is the finest level Azerbaijan publishes most figures at. Hexes carry only what is truly measured per place: terrain from elevation and land cover, and point features. Rayon figures are never invented at hex level. A Lens shading hexes by a Rayon statistic gives every hex in that Rayon the same value. We chose this over a map of Rayon polygons because hexes give the strategy-game look the project is about. We chose it over spreading figures across hexes because spreading would fake a precision the data doesn't have.

## Considered Options

- **Rayon polygons only:** honest about the data, but loses the game look.
- **25 km hexes, as in Karpathy's original map:** only ~140 hexes for Azerbaijan, too coarse to show its terrain.
- **Spreading Rayon figures across hexes by population** (Karpathy's approach for counties): looks finer, but presents estimates as data.
