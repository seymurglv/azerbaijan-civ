# Azerbaijan Civ

A strategy-game-style map of Azerbaijan in which real public statistics are presented in game terms.

## Geography

**Rayon**:
One of the ~77 official territorial units that statistics are published for: the rayons, including those of Nakhchivan, plus the cities of republican subordination (Bakı, Gəncə, Sumqayıt…).
_Avoid_: District, region, province, municipality

**Inner Rayon**:
One of the 12 administrative subdivisions inside Bakı. It is part of the **Capital**, not a **Rayon** or **City** of its own.
_Avoid_: Rayon (on its own), borough

**Hex**:
One hexagonal map tile, about 6 km across. It carries **Terrain** and map features.
_Avoid_: Tile, cell

**Terrain**:
The land type of a **Hex** (desert, steppe, forest, mountain, coast…), derived from real land cover and elevation.

## Game layer

**City**:
The game representation of one **Rayon**. Its **Borders** are that Rayon's official boundary.
_Avoid_: Town, settlement

**Capital**:
The **City** of Bakı.

**Borders**:
The set of **Hexes** that belong to a **City**.

**Yield**:
A game-style value (Gold, Food, Production…) derived from a **Real Figure**. It is always shown together with that figure.
_Avoid_: Score, stat

**Wonder**:
A notable real site, from a short hand-checked list, shown on the map as a landmark.

## Data

**Real Figure**:
An official statistic with its unit and year, e.g. "GDP ₼3.1bn (2025)".
_Avoid_: Raw value, metric

**Data Gap**:
A **Rayon** and statistic with no official figure. It is shown explicitly, never hidden.

**Snapshot**:
The full dataset as of the latest available year, produced by one run of the pipeline.

## Views

**Lens**:
A map coloring that shows one statistic across all **Cities** or **Hexes**.
_Avoid_: Layer, overlay

**City View**:
The detail panel for one **City**.

**Explorer**:
A table and scatter plot of any statistic across all **Cities**, linked to the map.
