# Part III. Data fusion

## Scientific purpose

Combine optical, radar and environmental data to test what each source adds, divide the territory into units, and estimate how exposed the archaeological sites are to urbanisation.

## Data used

| Source | Dates | Resolution |
|---|---|---|
| Sentinel-2 L2A, bands 2, 3, 4, 8 | 26 April 2016, 4 May 2026 | 10 m |
| Sentinel-1 RTC, VV and VH | 10 May 2016, 6 May 2026 | 10 m |
| Landsat 9 OLI-2 | 20 May 2026 | 30 m |
| Copernicus DEM, OpenStreetMap, results of Part II | 1985 to 2046 | 30 m |

## Content

| Folder | Content | Method |
|---|---|---|
| Optical_Radar_Fusion | Sentinel-1 and Sentinel-2 at 10 m, PCA without and with radar, correlations, test of classification | Lee filter 5 x 5, PCA on standardised bands |
| Multisource_Fusion | Land cover of 4 May 2026 from Sentinel-2 at 10 m and 30 m, comparison with Landsat | MLP |
| Territorial_Analysis | Four units: high flat areas, settled areas, dry or semi-irrigated crops, irrigated rice and floodable land | Land cover, slope and height above streams |
| Heritage_Exposure | Exposure index and its five classes, index of the fifteen structures, land cover around them | Mean of five ranks, equal weights |
| Synthesis_Maps | Built-up land, paddies, water and simulated expansion in one layer | Overlay |
| Processing_Parameters | Settings of every method (CSV), scenes used (JSON) | |

## Main results

- PCA of 2026 with radar: the first three components hold 49.9, 28.3 and 14.9% of the variance.
- Classification test on 106 points: 65.9% with Sentinel-2 alone and 68.1% with Sentinel-1 added. The gain is close to the variation between runs.
- Landsat and Sentinel-2 maps of 2026 agree on 71% of the common area.
- Exposure index of Ankadivory: 0.81 out of 1, very high. The index is a rank within the study area. It is not a probability of destruction and does not describe the condition of the site.

## Limits

- Pléiades layers (pansharpening, PCA and MNF at high resolution) are not distributed because of the licence of the image. Their settings are in Part I.
- TerraMind and deep learning were not used.
- The exposure layers cover the whole zone. The table of the fifteen structures has no positions.

## Formats

GeoTIFF (rasters, DEFLATE compression), QML (QGIS styles), CSV and JSON (tables and settings).

## Open the data

**QGIS (3.34 or later).** Open `../QGIS_Projects/Ankadivory_GIS_Data.qgz`: the layers of the three parts are already sorted, with their colours and legends. A single GeoTIFF or GeoPackage can also be dragged into QGIS. The `.qml` file with the same name gives its style.

**TerrSet.** Use File > Import > Government/Data Provider Formats > GEOTIFF/TIFF for the rasters. Class maps keep their integer codes. For a GeoPackage, first export the layer from QGIS as a Shapefile, then import it in TerrSet.

**CSV and JSON.** The CSV files use the semicolon as separator, the point as decimal mark and UTF-8 encoding.
