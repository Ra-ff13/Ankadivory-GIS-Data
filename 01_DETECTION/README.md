# Part I. Detection

## Scientific purpose

Prepare the satellite images, describe land cover around Ankadivory at three dates, choose the most accurate classification and measure the ditch sites already known or proposed as candidates.

## Data used

| Source | Dates | Resolution |
|---|---|---|
| Landsat 5 TM, Collection 2 Level-2 (path 159, row 073) | 8 March 1985, 21 May 2006 | 30 m |
| Landsat 9 OLI-2, Collection 2 Level-2 (path 159, row 073) | 20 May 2026 | 30 m |
| Copernicus DEM GLO-30 | 2010 to 2015 | 30 m |
| Pléiades 1A (not distributed, see below) | 25 April 2025 | 0.5 m |

## Content

| Folder | Content | Method |
|---|---|---|
| Satellite_Imagery/Landsat_Surface_Reflectance | Six bands for each date (blue, green, red, near infrared, SWIR1, SWIR2), validity masks | Scale factors of USGS, clouds and shadows masked |
| Satellite_Imagery/Colour_Composites | Six composites for each date | Same stretch at the three dates |
| Satellite_Imagery/Landsat_Metadata_and_Quality | Metadata, quality bands, addresses of the original files | |
| Study_Area | Image extents, 30 km study circle, 2 km squares that contain the ditch sites | |
| Relief_and_Water_Access | Elevation, slope, height above the nearest stream, distances to roads, water and urban centres | Terrain analysis in QGIS |
| Spectral_Indices | NDVI, NDWI, MNDWI, NDBI, NDMI, BSI, UI, SAVI, IBI | Formulas in Processing_Parameters |
| PCA_MNF | Six PCA and six MNF components for each date, variance, loadings | Principal components, Minimum Noise Fraction |
| Training_Samples | `Samples.gpkg`: training and validation points of the three dates. `08_Samples_For_Maps.gpkg`: the same points, simplified for the maps | Points read on images |
| Classifications/Unsupervised | ISODATA, K-means, SOM | Clusters, then grouped in classes |
| Classifications/Supervised | Random Forest, KNN, SVM, MLP, SOM | Hard maps, plus a soft output (confidence of the class) for Random Forest and MLP |
| Classifications/Final_Land_Cover | Land cover kept for the study | MLP |
| Archaeological_Detection | Measures of fifteen structures, six documented and nine candidates, without their positions | |
| Validation | Confusion matrices, accuracy of each method and class, second reading of 40 points of 2026 | Area-weighted accuracy |
| Processing_Parameters | Settings of every method (CSV), records of the runs (JSON) | |

Land cover codes: 1 water, 2 rice paddies, 3 other croplands, 4 natural vegetation, 5 bare soil, 6 built-up areas, 0 no data.

## Main results

- Accuracy of the final maps: 77.6% in 1985, 73.8% in 2006 and 75.0% in 2026, on independent points and weighted by area.
- The points were read on images. No field check was made. In a second reading of 40 points of 2026, 35 were decided and 7 of them kept the same class. The reference is therefore uncertain.
- Automatic detection on the Pléiades image did not find the documented ditch sites. The candidates come from visual reading and are not confirmed.

## Not in this folder

The Pléiades image and the layers calculated from it (median, Sobel, Laplacian, Canny, high-pass and directional filters, top-hat, GLCM texture, segmentation) are not distributed: the licence of the image limits it (© CNES 2025, distribution Airbus DS). Their settings are in `Processing_Parameters/Archaeological_Detection_Parameters.csv`. This is why there is no folder for spatial filters. Exact positions and digitised outlines of the archaeological sites are also withheld.

## Formats

GeoTIFF (rasters, DEFLATE compression), QML (QGIS styles), GeoPackage (vectors), CSV and JSON (tables and settings).

## Open the data

**QGIS (3.34 or later).** Open `../QGIS_Projects/Ankadivory_GIS_Data.qgz`: the layers of the three parts are already sorted, with their colours and legends. A single GeoTIFF or GeoPackage can also be dragged into QGIS. The `.qml` file with the same name gives its style.

**TerrSet.** Use File > Import > Government/Data Provider Formats > GEOTIFF/TIFF for the rasters. Class maps keep their integer codes. For a GeoPackage, first export the layer from QGIS as a Shapefile, then import it in TerrSet.

**CSV and JSON.** The CSV files use the semicolon as separator, the point as decimal mark and UTF-8 encoding.
