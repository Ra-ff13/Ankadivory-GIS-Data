# Part II. Data analysis

## Scientific purpose

Measure how land cover changed between 1985, 2006 and 2026, describe the growth of the built-up area and its effect on rice paddies, relate it to relief, distances and population, and simulate 2036 and 2046.

## Data used

| Source | Dates | Resolution |
|---|---|---|
| Final land cover of Part I (Landsat 5 and 9) | 8 March 1985, 21 May 2006, 20 May 2026 | 30 m |
| WorldPop R2025A | 2025 | 100 m |
| Copernicus DEM GLO-30 | 2010 to 2015 | 30 m |
| OpenStreetMap | 2026 extract | Vector |

## Content

| Folder | Content | Method |
|---|---|---|
| Land_Use_Changes | Areas of the classes, gains and losses, main transitions 2006-2026, stable areas | Comparison of the maps |
| Urban_Expansion | Built-up land by period, shape of the city, directions of growth | Patches, rings, sectors |
| Water_and_Rice_Paddies | Changes in water and paddies, fragmentation of the paddies, conversion by distance | Patches, distances |
| Population | Source raster, cells of 480 m, zones around the city and the site | Zonal sums, Spearman correlation |
| Spatial_Statistics | Grid of 480 m, correlations, Moran's I, OLS and GWR | 12,156 cells, 8 neighbours, 499 permutations |
| Transition_Matrices | Areas and probabilities for 1985-2006, 2006-2026 and 1985-2026 | Cross tabulation |
| Markov_CA_Markov | Test on 2026, scenarios S1 (trend 1985-2026) and S2 (trend 2006-2026) for 2036 and 2046, urbanisation potential | Markov chain with cellular automata, in Python |
| Markov_CA_Markov/Validation_2026 | Comparison of the simulated and observed maps of 2026 | Agreement, figure of merit |
| OpenStreetMap | Roads, waterways, water areas, places | |
| Processing_Parameters | Settings of every method (CSV), source of the population data (JSON) | |

## Main results

The figures below are for the circle of 30 km.

- Built-up land: 30 km² in 1985, 176 km² in 2006, 228 km² in 2026.
- Rice paddies: 277 km² in 1985, 378 km² in 2006, 235 km² in 2026. The mean patch falls from 9.8 to 8.0, then 5.9 ha. A patch is a group of pixels of the map. It does not correspond to a farm plot.
- Moran's I of built-up land: 0.69 in 1985, 0.76 in 2006, 0.84 in 2026.
- GWR: R² of 0.81 with 1,806 effective parameters. It explores the relations and does not prove a cause.
- Simulated built-up land in 2046: 333 km² (S1) and 278 km² (S2).

## Limits

- The image of 1985 dates from March, in the rainy season. The two others date from May. Water and paddies are compared most safely between 2006 and 2026.
- The maps of 2036 and 2046 are simulations. In the test on 2026, the figure of merit for new built-up land is 0.23.
- Scenario S3 (1 km protected around Ankadivory) is not distributed, because its shape gives the position of the site. Its totals are in `Markov_CA_Markov/24_Scenarios_2046.csv`.
- No comparable population data were found for 1985 and 2006.

## Formats

GeoTIFF (rasters, DEFLATE compression), QML (QGIS styles), GeoPackage (vectors), CSV and JSON (tables and settings).

## Open the data

**QGIS (3.34 or later).** Open `../QGIS_Projects/Ankadivory_GIS_Data.qgz`: the layers of the three parts are already sorted, with their colours and legends. A single GeoTIFF or GeoPackage can also be dragged into QGIS. The `.qml` file with the same name gives its style.

**TerrSet.** Use File > Import > Government/Data Provider Formats > GEOTIFF/TIFF for the rasters. Class maps keep their integer codes. For a GeoPackage, first export the layer from QGIS as a Shapefile, then import it in TerrSet.

**CSV and JSON.** The CSV files use the semicolon as separator, the point as decimal mark and UTF-8 encoding.
