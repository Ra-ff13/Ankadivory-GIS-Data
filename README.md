# Ankadivory GIS data

GIS data of the study *Urban Expansion and Land Use Changes around the Archaeological Site of Ankadivory, Madagascar* (1985, 2006 and 2026, with simulations for 2036 and 2046).

AMADOU Rafate, FARR Natalie, GEOFFROY Juliette. Aix-Marseille University, Master 1 Geomatics and Spatial Modelling, 2026-2027. Supervisor: Professor Sébastien Gadal.

Presentation of the study: https://ra-ff13.github.io/Ankadivory/

| Folder | Content |
|---|---|
| [01_DETECTION](01_DETECTION) | Satellite images, study area, relief, spectral indices, PCA and MNF, samples, classifications, archaeological structures, validation |
| [02_DATA_ANALYSIS](02_DATA_ANALYSIS) | Land use changes, urban expansion, water and rice paddies, population, spatial statistics, transition matrices, Markov and CA-Markov |
| [03_DATA_FUSION](03_DATA_FUSION) | Optical and radar fusion, Landsat with Sentinel-2, territorial units, heritage exposure, synthesis |
| [QGIS_Projects](QGIS_Projects) | One QGIS project with the 187 layers of the three parts |
| [Processing_Scripts](Processing_Scripts) | Python scripts |

Each part has its own README. [DATA_CATALOG.csv](DATA_CATALOG.csv) gives the source, date, resolution, projection, format and size of every file.

## Download

- Everything (1.6 GB): click **Code**, then **Download ZIP**, and extract the folder.
- One file: open it on this page and click **Download raw file**.
- One part, with Git:

```
git clone --filter=blob:none --sparse https://github.com/Ra-ff13/Ankadivory-GIS-Data.git
cd Ankadivory-GIS-Data
git sparse-checkout set 02_DATA_ANALYSIS
```

## Open in QGIS

Extract the whole folder, then open `QGIS_Projects/Ankadivory_GIS_Data.qgz` in QGIS 3.34 or later. The paths are relative: keep the folders together.

## Before using the data

- Projection: WGS 84 / UTM zone 38S (EPSG:32738). WorldPop and the two source tiles of the DEM are in EPSG:4326. The Landsat quality bands are in EPSG:32638, as delivered by USGS.
- Class maps are exact copies at full extent. Landsat layers with decimal values are cut to the square around the study circle. Decimal values, Sentinel layers included, are rounded by 0.05% at most to reduce the size of the files. The resolution is unchanged. The statistics of the study were calculated on the full files.
- The maps of 2036 and 2046 are simulations.

## Data not included

- Exact positions and outlines of the archaeological sites. `01_DETECTION/Study_Area/Study_Area.gpkg` gives 2 km squares only.
- Scenario S3, whose shape gives the position of the site.
- Pléiades image of 25 April 2025 and the layers calculated from it (© CNES 2025, distribution Airbus DS).
- Original Landsat bands: they are free, and `01_DETECTION/Satellite_Imagery/Landsat_Metadata_and_Quality/Landsat_download_links.csv` gives their addresses.

## Sources and licences

| Data | Credit | Terms |
|---|---|---|
| Landsat 5 and 9, Collection 2 Level-2 | U.S. Geological Survey | Public domain |
| Sentinel-1 and Sentinel-2 | Contains modified Copernicus Sentinel data 2016 and 2026 | Free use with credit |
| Copernicus DEM GLO-30 | © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA | Free use with credit |
| OpenStreetMap | © OpenStreetMap contributors | ODbL |
| WorldPop R2025A | WorldPop, University of Southampton | CC BY 4.0 |
